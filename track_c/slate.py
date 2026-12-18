"""Outcome-blind theorem slate for C06. Inputs are C01S raw, Imports.lean output and mode."""
from collections import defaultdict
import hashlib
import json
import sys

from analyze import heldout, load


def build(data, graph, mode):
    pool = [r for r in data if "t:Eq" in r["x"]]
    pool.sort(key=lambda r:hashlib.sha256(("C06"+r["name"]).encode()).digest())
    smoke = [r["name"] for r in pool if not heldout(r["module"])][:16]
    targets = [r for r in pool if (r["name"] in smoke)==(mode=="smoke")][:4096]
    ancestors = {}
    def imports(m):
        if m not in ancestors:
            direct = {d for d in graph[m] if d in graph}
            ancestors[m] = direct.union(*(imports(d) for d in direct))
        return ancestors[m]
    features = [{f for f in r["x"] if f.startswith("t:") and f!="t:Eq"} for r in pool]
    index = defaultdict(list)
    keys = {}
    for j,r in enumerate(pool):
        keys[r["name"]] = j
        for f in features[j]:
            index[f].append(j)
    for target in targets:
        key = target["name"]
        f = features[keys[key]]
        previous = imports(target["module"])
        overlap = defaultdict(int)
        for tag in f:
            for j in index[tag]:
                if pool[j]["module"] in previous and pool[j]["type"]!=target["type"]:
                    overlap[j] += 1
        ordered = sorted(overlap, key=lambda j: (-overlap[j]/(len(f)+len(features[j])-overlap[j]),
                                                 pool[j]["name"]))
        # A tagged target constant need not be the head. Filter actual Eq in Lean.
        yield [key]+[pool[j]["name"] for j in ordered[:16]]


if __name__=="__main__":
    _,rows = load(sys.argv[1])
    with open(sys.argv[2]) as f:
        graph = dict(json.loads(l[4:]) for l in f if l.startswith("MOD "))
    for slate in build(rows,graph,sys.argv[3]):
        assert all("\t" not in n and "\n" not in n for n in slate)
        print(*slate,sep="\t")
