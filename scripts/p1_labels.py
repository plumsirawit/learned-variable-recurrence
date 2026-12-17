#!/usr/bin/env python3
"""P1 value labels from dumped search trees (reports/prover/p1_protocol.md).

Label per node: 1 if on the found proof path (root .. closer's parent); 0 if expanded and no proof in its subtree
(i.e. not on the path, since one proof closes the search); unexpanded nodes off the path are censored (dropped).
Usage: p1_labels.py OUT.jsonl.gz trees_*.jsonl.gz ...   Prints label counts and tree statistics."""
import collections
import gzip
import json
import sys


def labels(tree):
    nodes = tree["nodes"]; path = set()
    if tree.get("closer"):
        i = tree["closer"]["parent"]
        while i is not None:
            path.add(i); i = nodes[i]["parent"]
    for n in nodes:
        if n["id"] in path:
            yield n, 1
        elif n["expanded"]:
            yield n, 0


def main():
    out, files = sys.argv[1], sys.argv[2:]
    st = collections.Counter()
    with gzip.open(out, "wt") as f:
        for fn in files:
            for l in gzip.open(fn, "rt"):
                t = json.loads(l); st["trees"] += 1; st["solved"] += t.get("closer") is not None
                st["nodes"] += len(t["nodes"]); st["expanded"] += sum(n["expanded"] for n in t["nodes"])
                for n, y in labels(t):
                    st[f"y{y}"] += 1
                    f.write(json.dumps({"file": t["file"], "decl": t["decl"], "id": n["id"], "depth": n["depth"],
                                        "goal": n["goal"], "y": y}) + "\n")
    print(json.dumps(st))


if __name__ == "__main__":
    main()
