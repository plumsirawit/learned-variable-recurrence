"""Fixed follow-up sample on already exposed training controls, no solutions."""

from collections import defaultdict
import json
from pathlib import Path
from .amended import load, R
from .corpus import sha
from .night import OUT, active
from .release import stamp
from .release_audit import write
from . import screen_calibrate as sc


def priority(u):
    return stamp(["pair-review", u])


def main():
    active()
    p = OUT / "value_all"
    r = load(R / "night/calibration.json")
    if (
        sha(Path(sc.__file__)) != r["code"]
        or sha(p / "receipt.json") != r["source"]
        or load(p / "receipt.json")["result"] != sha(p / "rows.jsonl")
        or r["protected_inputs"]
    ):
        raise ValueError("scope")
    groups = defaultdict(list)
    with (p / "rows.jsonl").open() as f:
        for u, t, expr, d in map(json.loads, f):
            if t:
                groups[stamp(expr)].append(u)
    ref, repeats, probes = sc.split(groups)
    if stamp([ref, repeats, probes]) != r["split"]:
        raise ValueError("split")
    selected = set(ref + probes)
    docs = {}
    with (p / "rows.jsonl").open() as f:
        for j, (u, t, expr, d) in enumerate(map(json.loads, f)):
            if j % 1000 == 0:
                active()
            if u in selected:
                docs[u] = t, sc.windows(t), sc.trees(expr)
    left = sc.Index([docs[u][1] for u in ref], 70)
    right = sc.Index([docs[u][2] for u in ref], 75)
    rows = []
    for u in sorted(probes, key=priority):
        t, a, b = docs[u]
        l = left.lookup(a)
        g = right.lookup(b)
        ids = set(l) | set(g)
        if not ids:
            continue
        i = min(ids, key=lambda i: priority(ref[i]))
        rows.append([u, ref[i], sorted(l.get(i, ())), sorted(g.get(i, ())), t, docs[ref[i]][0]])
    if len(rows) != r["queries"]["any"] or len(rows) != 302:
        raise ValueError("drift")
    keep = rows[:12]
    file = OUT / "sample12.json"
    print(
        json.dumps(
            dict(
                code=sha(Path(__file__)),
                split=r["split"],
                selected=write(file, keep),
                reviewed_candidates=len(keep),
                protected_inputs=0,
                uses=[],
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
