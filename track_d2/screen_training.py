"""Closed calibration on reviewed v3 training assignments only. No external reader."""

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import unicodedata

from .amended import read_graph, load
from . import extra_project, extension5
from .release_v5 import EXTRA
from .pack_extension5 import PROFILE
from .cohort3 import documents
from .corpus import sha
from .frontier import NAME, MANIFEST, inputs, W, digest
from .night import active, OUT
from .project_check import PROJECT
from .release import stamp
from .release_audit import write
from .release_v4 import project, CANONICAL
from .replay import ALLOWED, LIBS, LEAN
from .screen_build import source

BIN = OUT / "screen_bound/screen"
SRC = "a460cf11b4a7375cd9d58cd16d830f2a23339de24270553b719886ae788d333e"
BUILD = "8a107f805713aabb8f870996ee86d8fa42ad0957b4ace5f9ceb8337e830fcf96"


def leaves(raw, ranges, start, end):
    tokens = []
    pos = start
    for a, b in sorted(set(map(tuple, ranges))):
        if a == b or b <= start or a >= end:
            continue
        if not pos <= a < b <= end or raw[pos:a].strip():
            raise ValueError("syntax range")
        tokens.append(unicodedata.normalize("NFC", raw[a:b].decode()))
        pos = b
    if raw[pos:end].strip() or not tokens or tokens[-1] != ":=":
        raise ValueError("head")
    return tokens[:-1]


def collect(job):
    active()
    path, text, rows = job
    data = text.encode()
    if sha(BIN) != BUILD or "\0" in text:
        raise ValueError("probe")
    offsets = [0]
    for line in text.splitlines(True):
        offsets.append(offsets[-1] + len(line.encode()))
    queries = {}
    for r in rows:
        head = r["head"]
        marker = NAME.match(head)
        start = offsets[r["line"] - 1]
        span = head + r["body"]
        stop = start + len(span.encode())
        if (
            digest(span) != r["id"]
            or data[start:stop] != span.encode()
            or marker[1] != r["name"]
            or stop in queries
        ):
            raise ValueError("span")
        queries[stop] = (r, start + len(head[: marker.end(1)].encode()), start + len(head.encode()))
    q = "\n".join(f"{stop} {row['name']}" for stop, (row, _, _) in queries.items())
    p = subprocess.run(
        ["prlimit", "--as=34359738368", "--cpu=110", "--", str(BIN)],
        input=path + "\0" + q + "\0" + text,
        cwd=OUT,
        text=True,
        capture_output=True,
        timeout=140,
        env=dict(
            LEAN_PATH=LIBS,
            LEAN_SYSROOT=str(LEAN.parent.parent),
            LEAN_NUM_THREADS="1",
            PATH=str(LEAN.parent) + ":/usr/bin:/bin",
        ),
    )
    if p.returncode or p.stderr or not p.stdout.endswith("D2_COMPLETE\n"):
        raise ValueError("compiler")
    result = []
    for line in p.stdout.splitlines():
        if not line.startswith("D2_TARGET "):
            continue
        v = json.loads(line[10:])
        row, a, b = queries.pop(v["stop"])
        if set(v["axioms"]) - ALLOWED or not ("." + v["name"]).endswith("." + row["name"]):
            raise ValueError("binding")
        try:
            (end,) = v["values"]
            tokens = leaves(data, v["leaves"], a, end)
        except ValueError:
            tokens = None
            end = None
        result.append([row["id"], tokens, v["type"], None if end is None else end - b])
    if queries:
        raise ValueError("unresolved")
    return result


def controls():
    raw = "import Init\n"
    rows = []
    for i, (v, n) in enumerate([("a", 1), ("b", 1), ("a", 2), ("a", 1)]):
        name = f"exampleD{i}"
        head = f"theorem {name} ({v} : Nat) : {v} + {n} = {v} + {n} :="
        body = " by rfl" if i < 3 else " by exact Eq.refl _"
        rows.append(dict(head=head, body=body, id=digest(head + body), line=i + 2, name=name))
        raw += head + body + "\n"
    a, b, c, d = collect(("Mathlib/ScreenExample.lean", raw, rows))
    if (
        a[1] != list("(a") + [":", "Nat", ")", ":", "a", "+", "1", "=", "a", "+", "1"]
        or a[1] == b[1]
        or a[2] != b[2]
        or a[2] == c[2]
        or a[1:] != d[1:]
    ):
        raise ValueError("synthetic")
    nested = "theorem nested : (let x := 1; x) = 1 := by rfl"
    head, sep, body = nested.partition(":=")
    row = dict(head=head + sep, body=body, id=digest(nested), line=2, name="nested")
    (bound,) = collect(("Mathlib/ScreenNested.lean", "import Init\n" + nested + "\n", [row]))
    if bound[3] != nested.rindex(":=") - nested.index(":=") or a[3] != 0:
        raise ValueError("nested")
    try:
        leaves(b" x := by", [[1, 2], [3, 5], [6, 8]], 0, 7)
    except ValueError:
        return 6
    raise ValueError("boundary")


def roster():
    active()
    if (
        digest(source()) != SRC
        or sha(BIN.with_name("Screen.lean")) != SRC
        or sha(W / "runtime/lakefile.lean") != PROJECT
    ):
        raise ValueError("tool")
    _, m = read_graph(3)
    types = project()
    groups = defaultdict(list)
    pins = inputs(MANIFEST)
    jobs = {}
    for i, text, rows in documents({"dense", "sft"}):
        path = pins[i][0]
        if (W / "runtime" / path).read_bytes() != text.encode():
            raise ValueError("path")
        jobs[i] = (path, text, rows)
        for r in rows:
            groups[types[r["id"]]].append(i)
    for directory, expected in [("extra5a", EXTRA), ("more5b", PROFILE)]:
        folder = OUT / directory
        meta = load(folder / "receipt.json")
        if sha(folder / "receipt.json") != expected or sha(folder / "targets.json") != meta.get(
            "targets", meta.get("project_targets")
        ):
            raise ValueError("sources")
        more = load(folder / "targets.json")
        if types.keys() & more.keys():
            raise ValueError("overlap")
        types.update({u: v if isinstance(v, str) else v["target"] for u, v in more.items()})
    for i, d, _, assigned in [
        *((i, d, n, t) for i, _, d, t, n in extra_project.documents()),
        *extension5.extra(),
    ]:
        rows = [r for r in d["decls"] if r["id"] in assigned]
        if not rows:
            continue
        if i in jobs or (W / "runtime" / d["path"]).read_bytes() != d["raw"].encode():
            raise ValueError("module")
        jobs[i] = (d["path"], d["raw"], rows)
        for r in rows:
            groups[types[r["id"]]].append(i)
    include = {i for modules in groups.values() if len(modules) > 1 for i in modules}
    order = sorted(jobs, key=lambda i: (i not in include, stamp(["screen", i])))
    wanted = []
    seen = set()
    for i in order:
        wanted.append(jobs[i])
        seen.update(types[r["id"]] for r in jobs[i][2])
    if seen != set(types.values()) or sum(len(j[2]) for j in wanted) != len(types):
        raise ValueError("size")
    return (
        dict(
            code=sha(Path(__file__)),
            records=m["records"],
            project=CANONICAL,
            tool=BUILD,
            roster=stamp([r["id"] for _, _, rows in wanted for r in rows]),
            controls=controls(),
            uses=[],
            training_authorization=False,
            protected_inputs=0,
        ),
        wanted,
        types,
    )


def main(label):
    if label not in ("value_pilot", "value_all"):
        raise ValueError("scope")
    pin, jobs, types = roster()
    if label == "value_pilot":
        jobs = jobs[:5]
    else:
        prior = OUT / "value_pilot"
        pilot = json.loads((prior / "receipt.json").read_bytes())
        if (
            any(pilot[k] != v for k, v in pin.items())
            or pilot["result"] != sha(prior / "rows.jsonl")
            or pilot["incomplete"]
        ):
            raise ValueError("pilot")
    folder = OUT / label
    folder.mkdir(mode=0o700)
    dest = folder / "rows.jsonl"
    incomplete = n = 0
    with ThreadPoolExecutor(10) as pool, dest.open("x") as out:
        for rows in pool.map(collect, jobs):
            for u, tokens, expr, shift in rows:
                if types[u] != stamp(expr):
                    raise ValueError("type difference")
                n += 1
                incomplete += int(not tokens)
                print(json.dumps([u, tokens, expr, shift], separators=(",", ":")), file=out)
    pin.update(modules=len(jobs), result=sha(dest), count=n, incomplete=incomplete)
    write(folder / "receipt.json", pin)
    print(json.dumps(pin, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
