"""Measure goal-linked rights holds on the diagnostic trace. No splits or grants."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import gzip, json, sys, tarfile

from . import range_rights as rights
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

PIN = "20595cd522918c34fca6e7a6f2d47b7d1df0d72ed5ab6d21b4580c9db6284266"


def measure():
    path = OUT / "range_rights2.json"
    require(s.f.sha(path) == PIN)
    report = json.loads(path.read_bytes())
    require(report["implementation"] == s.f.sha(Path(rights.__file__)))
    require(report["policy"] == s.f.sha(Path(rights.policy.__file__)))
    require(report["parent"] == rights.PIN)
    folder = private(WORK / ("rights-" + report["engine"]))
    record = json.loads(private(folder / "index").read_bytes())
    require(digest(record) == report["index"])
    require(
        record["license"]
        == s.f.sha(private(folder / "LICENSE"))
        == rights.policy.LICENSE
    )
    require(record["revision"] == s.f.BASE and record["trace_archive"] == s.d.ARCHIVE)
    for obj in (report, record):
        require(not any(obj[k] for k in ("release", "training", "grants", "uses")))
    root, parent = rights.inputs()
    require([p for p, _ in record["parts"]] == parent["parts"])
    first, groups, colors, pairs = {}, {}, {}, {}
    counts = Counter()

    def find(k):
        while groups[k] != k:
            groups[k] = groups[groups[k]]
            k = groups[k]
        return k

    with tarfile.open(fileobj=BytesIO(s.d.archive()[0]), mode="r:") as tar:
        for part, pin in record["parts"]:
            check()
            block = json.loads(private(root / part).read_bytes())
            notes = json.loads(private(folder / pin).read_bytes())
            require(digest(block) == part and digest(notes) == pin)
            for (key, steps), note in zip(block, notes, strict=True):
                require(key == [note["content"], note["trace"]] and not note["uses"])
                color = note["decision"]
                require(color in {"GREEN", "YELLOW", "RED"})
                member = "traces/" + note["path"].replace("/", "__") + ".json.gz"
                raw = tar.extractfile(member).read()
                require(sha256(raw).hexdigest() == key[1])
                trace = json.loads(gzip.decompress(raw))
                require(trace["file"] == note["path"] and not trace["errors"])
                for coords, uid, *_ in steps:
                    i, start, end = coords[:3]
                    row = trace["tactics"][i]
                    g, t = row["goals"], row["tactic"]
                    require(digest([g, t]) == uid)
                    decl = digest([key, start, end])
                    groups.setdefault(decl, decl)
                    require(colors.setdefault(decl, color) == color)
                    groups[find(decl)] = find(first.setdefault(g, decl))
                    pairs.setdefault(uid, (g, t.strip(), decl))
                    counts[color] += 1
    require(
        counts == report["occurrences"]
        and Counter(colors.values()) == report["declarations"]
    )
    require(
        len(pairs) == parent["counts"]["pairs"]
        and len(first) == parent["counts"]["goals"]
    )
    require(len({(g, t) for g, t, _ in pairs.values()}) == len(pairs))
    components = {find(d) for d in colors}
    require(len(components) == 35218)
    holds = {find(d) for d, c in colors.items() if c != "GREEN"}
    selected = [(g, t) for g, t, d in pairs.values() if find(d) not in holds]
    require(len(selected) <= report["distinct_pairs"]["GREEN"])
    return dict(
        implementation=s.f.sha(Path(__file__)),
        parent=PIN,
        grants=0,
        training=False,
        release=False,
        uses=[],
        components=len(components - holds),
        declarations=sum(find(d) not in holds for d in colors),
        distinct=len(selected),
        extra_hold=report["distinct_pairs"]["GREEN"] - len(selected),
        goals=len({g for g, t in selected}),
        tactics=len({t for g, t in selected}),
        labels=sum(len(t) + 1 for g, t in selected),
        chars=sum(len(g + t) for g, t in selected),
        utf8=sum(len((g + t).encode()) for g, t in selected),
        truncated=sum(len(g) > 1200 for g, t in selected),
    )


if __name__ == "__main__":
    (label,) = sys.argv[1:]
    path = OUT / f"range_group{label}.json"
    require(label.isdigit() and not path.exists())
    with reserve("pc_rangegroup", 95, 1):
        check(95)
        doc = measure()
        check()
        immutable(path, (json.dumps(doc, sort_keys=True, indent=2) + "\n").encode())
