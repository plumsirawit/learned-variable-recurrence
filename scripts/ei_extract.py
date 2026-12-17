#!/usr/bin/env python3
"""P2: (goal, tactic) training pairs from verified search proofs (reports/prover/p2_protocol.md).

Reads results_*.jsonl and trees_*.jsonl.gz of one or more search dirs. Keeps proofs with verified == True only.
Per theorem keeps the shortest verified proof over all given dirs (earlier dir wins ties). Walks the proof path
in the tree dump: (state goal, tactic to the next state) for each step, then (last state, closing tactic).
Goals get the policy's retrieval premises (ret_v0, top-k, declaration itself dropped) exactly as at search time.
Track filter: atomic pairs must be atomic-class and strict-atomic, as in the policy's training data.
Usage: ei_extract.py '{"dirs": [...], "out": ".../pairs.jsonl.gz", "track": "atomic", "retriever": "ret_v0", "k": 16}'"""
import glob
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mathlib_dataset as MD  # noqa: E402
import train_tacgen as TG  # noqa: E402


def main():
    sp = json.loads(sys.argv[1])
    best = {}
    for d in sp["dirs"]:
        ver = {}
        for fn in glob.glob(f"{d}/results_*.jsonl"):
            for l in open(fn):
                r = json.loads(l)
                if r.get("verified"):
                    ver[(r["file"], r["decl_line"])] = r["proof"]
        for fn in glob.glob(f"{d}/trees_*.jsonl.gz"):
            for l in gzip.open(fn, "rt"):
                t = json.loads(l); key = (t["file"], t["decl_line"])
                if key not in ver or not t.get("closer"):
                    continue
                nodes = t["nodes"]; path = []; i = t["closer"]["parent"]
                while i is not None:
                    path.append(nodes[i]); i = nodes[i]["parent"]
                path.reverse()
                steps = [(path[j]["goal"], path[j + 1]["tac"]) for j in range(len(path) - 1)]
                steps.append((path[-1]["goal"], t["closer"]["tac"]))
                if [s[1] for s in steps] != ver[key]:
                    print("path/proof mismatch", key, flush=True); continue
                if key not in best or len(steps) < len(best[key][1]):
                    best[key] = (t["decl"], steps)
    pairs = []
    for (f, _), (decl, steps) in best.items():
        for g, tac in steps:
            if sp["track"] == "atomic" and (MD.cls_of(MD.head_of(tac)) != "atomic" or not TG.strict_atomic(tac)):
                continue
            pairs.append({"file": f, "decl": decl, "goal": g, "tactic": tac.strip()})
    if sp.get("retriever") and pairs:
        import retrieve_premises as RP
        R = RP.Retriever(sp["retriever"], sp.get("device", "cuda"))
        for i in range(0, len(pairs), 256):
            ch = pairs[i:i + 256]
            names = R.topk([p["goal"] for p in ch], sp.get("k", 16), [p["file"] for p in ch], [p["decl"] for p in ch])
            for p, n in zip(ch, names):
                p["goal"] = TG.with_premises(p["goal"], n)
    with gzip.open(sp["out"], "wt") as f:
        for p in pairs:
            f.write(json.dumps(p) + "\n")
    print(json.dumps({"theorems": len(best), "pairs": len(pairs),
                      "one_liners": sum(len(s) == 1 for _, s in best.values())}))


if __name__ == "__main__":
    main()
