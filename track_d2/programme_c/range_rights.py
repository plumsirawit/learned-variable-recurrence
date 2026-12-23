"""Programme C source review, independent of historical assignments. No role grants."""

from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json, re, subprocess as sp, sys

from .. import release_audit as policy
from . import range_source as source
from .range_union import (
    OUT,
    WORK,
    check,
    digest,
    require,
    private,
    reserve,
    immutable,
    s,
)

PIN = "64d264a5a3fae8d62526966bfe69ea530e30c13b3a7d9683a1dddd32abbf9bd6"
RESTRICTION = re.compile(
    r"(?i)\b(?:no[- ]?(?:ai|machine learning)|not (?:licensed|permitted) for|all rights reserved|no[- ]?derivatives|non[- ]?commercial|prohibit(?:s|ed)? (?:model |machine )?training|CC[- ]BY[- ](?:NC|ND))\b"
)


# The pinned Mathlib header template explicitly grants Apache 2.0 on
# the following line. Ignore only that one occurrence in the first notice.
STANDARD = re.compile(
    r"(?m)^Copyright [^\r\n]+ (?P<phrase>All rights reserved)\.\n"
    r"Released under Apache 2\.0 license as described in the file LICENSE\.$"
)


def restricted(text, note):
    standard = STANDARD.search(note)
    offset = len(text) - len(text.lstrip())
    allowed = None
    if standard and text.startswith(note, offset):
        allowed = tuple(offset + i for i in standard.span("phrase"))
    return any(m.span() != allowed for m in RESTRICTION.finditer(text))


def inputs():
    path = OUT / "range_source1.json"
    require(s.f.sha(path) == PIN)
    audit = json.loads(path.read_bytes())
    require(audit["implementation"] == s.f.sha(Path(source.__file__)))
    path = OUT / "range_parents1.json"
    require(s.f.sha(path) == audit["parent"] == source.PIN)
    parent = json.loads(path.read_bytes())
    root = private(WORK / ("diagnostic-parents-" + parent["engine"]))
    index = json.loads(private(root / "index").read_bytes())
    require(digest(index) == parent["index"] and index["counts"] == audit["counts"])
    for obj in (audit, parent, index):
        require(not any(obj[k] for k in ("release", "training", "grants", "uses")))
    return root, index


def review():
    s.room(64 << 20)
    root, index = inputs()
    require(policy.REV == s.f.BASE)
    license_text = s.f.git(s.f.SOURCE, "show", s.f.BASE + ":LICENSE")
    require(sha256(license_text).hexdigest() == policy.LICENSE)
    tree = s.d.inventory()
    files = {
        k: h
        for h, k in (
            line.split("  ", 1) for line in s.d.archive()[1].decode().splitlines()
        )
    }
    modules = {
        (blob, files["traces/" + p.replace("/", "__") + ".json.gz"]): (p, oid)
        for p, (oid, blob, _) in tree.items()
    }
    require(len(modules) == 8743)
    names = (
        s.f.git(s.f.SOURCE, "ls-tree", "-r", "--name-only", s.f.BASE)
        .decode()
        .splitlines()
    )
    notices = {
        p
        for p in names
        if re.fullmatch(
            r"(?i)(?:licen[sc]e|copying|notice|copyright)(?:[.-].*)?", Path(p).name
        )
    }
    require("LICENSE" in notices)
    engine = digest(
        [PIN, policy.LICENSE, s.f.sha(Path(policy.__file__)), s.f.sha(Path(__file__))]
    )
    folder = WORK / ("rights-" + engine)
    folder.mkdir(exist_ok=True, mode=0o700)
    private(folder)
    immutable(folder / "LICENSE", license_text)
    require(s.f.sha(private(folder / "LICENSE")) == policy.LICENSE)
    reasons = Counter()
    by_file = Counter()
    declarations = Counter()
    occurrences = Counter()
    pair_sources = defaultdict(set)
    parts = []
    with sp.Popen(
        ["git", "--no-replace-objects", "-C", str(s.f.SOURCE), "cat-file", "--batch"],
        stdin=sp.PIPE,
        stdout=sp.PIPE,
    ) as git:
        try:
            for part in index["parts"]:
                check()
                block = json.loads(private(root / part).read_bytes())
                require(digest(block) == part)
                notes = []
                for key, steps in block:
                    path, oid = modules.pop(tuple(key))
                    git.stdin.write((oid + "\n").encode())
                    git.stdin.flush()
                    obj, kind, size = git.stdout.readline().decode().split()
                    require(oid == obj and kind == "blob" and 0 < int(size) < 32 << 20)
                    raw = git.stdout.read(int(size))
                    require(
                        sha256(raw).hexdigest() == key[0]
                        and git.stdout.read(1) == b"\n"
                    )
                    text = raw.decode()
                    color, why, note = policy.assessment(text)
                    scoped = sorted(
                        p
                        for p in notices - {"LICENSE"}
                        if Path(p).parent in Path(path).parents
                    )
                    if color == "GREEN" and (scoped or restricted(text, note)):
                        color, why = "YELLOW", "scope_or_restriction"
                    by_file[color] += 1
                    occurrences[color] += len(steps)
                    declarations[color] += len({tuple(row[0][1:3]) for row in steps})
                    reasons[why] += 1
                    for _, uid, *_ in steps:
                        pair_sources[uid].add(color)
                    notes.append(
                        dict(
                            path=path,
                            blob=oid,
                            content=key[0],
                            trace=key[1],
                            header=note,
                            scope=scoped,
                            decision=color,
                            reason=why,
                            uses=[],
                        )
                    )
                pin = digest(notes)
                immutable(folder / pin, s.encode(notes))
                require(digest(json.loads(private(folder / pin).read_bytes())) == pin)
                parts.append([part, pin])
        finally:
            git.stdin.close()
        require(git.wait() == 0)
    expected = index["counts"]
    for k, v in (
        ("modules_with_matches", by_file),
        ("declarations", declarations),
        ("steps", occurrences),
    ):
        require(sum(v.values()) == expected[k])
    require(len(pair_sources) == expected["pairs"])
    counts = Counter(
        "RED" if "RED" in colors else "YELLOW" if "YELLOW" in colors else "GREEN"
        for colors in pair_sources.values()
    )
    record = dict(
        engine=engine,
        revision=s.f.BASE,
        origin="https://github.com/leanprover-community/mathlib4",
        source_index=s.d.SOURCE,
        license=policy.LICENSE,
        trace_archive=s.d.ARCHIVE,
        tracer_handoff=s.d.HANDOFF,
        teacher=None,
        transformation="Original traced goal and verbatim tactic span. Diagnostic references only.",
        parts=parts,
        training=False,
        release=False,
        uses=[],
        grants=0,
    )
    immutable(folder / "index", s.encode(record))
    require(
        digest(json.loads(private(folder / "index").read_bytes())) == digest(record)
    )
    return dict(
        engine=engine,
        parent=PIN,
        index=digest(record),
        policy=s.f.sha(Path(policy.__file__)),
        implementation=s.f.sha(Path(__file__)),
        files=by_file,
        reasons=reasons,
        declarations=declarations,
        occurrences=occurrences,
        distinct_pairs=counts,
        mixed_sources=sum(len(c) > 1 for c in pair_sources.values()),
        training=False,
        release=False,
        uses=[],
        grants=0,
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    path = OUT / f"range_rights{label}.json"
    require(label.isdigit() and not path.exists())
    with reserve("pc_rangerights", 130, 1):
        check(130)
        doc = review()
        check()
        immutable(path, (json.dumps(doc, sort_keys=True, indent=2) + "\n").encode())
