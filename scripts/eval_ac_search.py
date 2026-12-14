#!/usr/bin/env python3
"""Budget-matched search evaluation of a trained AC policy (stage 1/2), plus proof dumps for independent checking.

For each test cell: best-first search where a node's priority is its path's cumulative policy NLL (uniform-cost
search over -log pi), budget B in {1 (greedy-like), 16, 64, 256, 1024} node expansions (one expansion = one model
call on one state). Searches for all goals of a cell run in lockstep so model calls are batched. The found proofs
are written to <run>/search_proofs.jsonl (tactic strings) for scripts/verify_proofs.py.
Usage: eval_ac_search.py <run_dir> [...] [--budgets 16,64,256,1024] [--device cuda] [--split test]"""
import argparse
import heapq
import importlib.util
import json
import random
import sys
import time
from pathlib import Path

import torch

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
import lvr.prover_ac as A  # noqa: E402

_s = importlib.util.spec_from_file_location("tp", REPO / "scripts/train_prover_ac.py")
_argv = sys.argv; sys.argv = [_argv[0], '{"device": "cuda"}']      # keep the GPU visible on import
TP = importlib.util.module_from_spec(_s); _s.loader.exec_module(TP)
sys.argv = _argv


def load(run, dev):
    spec = json.loads((Path(run) / "result.json").read_text())["spec"]
    m = TP.Net(spec["arm"], d=spec.get("d", 192), h=spec.get("h", 6), ffn=spec.get("ffn", 880), r=spec.get("r", 6),
               nb=spec.get("nb", 4)).to(dev)
    if spec.get("steps", 1) > 0:
        m.load_state_dict(torch.load(Path(run) / "weights.pt", map_location=dev))
    m.eval()
    return m, spec


@torch.no_grad()
def search(m, arm, items, budget, dev, rng, chunk=512):
    """Lockstep uniform-cost search over -log pi. Returns per item (proof tactics or None, expansions)."""
    cnt = len(items)
    pq = [[(0.0, 0, u, ())] for u, _, _ in items]
    seen = [{u} for u, _, _ in items]
    exp = [0] * cnt; out = [None] * cnt; ctr = 1
    for i, (u, t, _) in enumerate(items):
        if u == t:
            out[i] = []
    while True:
        live = [i for i in range(cnt) if out[i] is None and pq[i] and exp[i] < budget]
        if not live:
            break
        pops = [(i, heapq.heappop(pq[i])) for i in live]
        for c0 in range(0, len(pops), chunk):
            part = pops[c0:c0 + chunk]
            exs = [TP.make_example(node[2], items[i][1], None, arm, rng) for i, node in part]
            lp = torch.log_softmax(m(TP.collate(exs, arm, dev)), -1).cpu()
            for (i, (g, _, w, tr)), row in zip(part, lp):
                exp[i] += 1
                if out[i] is not None:
                    continue
                paths = [p for p, _ in A.nodes(w)]
                for a in range(len(row)):
                    if row[a] <= -1e30:
                        continue
                    act = (paths[a // 3], a % 3)
                    v = A.put(w, act[0], A.rewrite(A.get(w, act[0]), act[1]))
                    if v in seen[i]:
                        continue
                    seen[i].add(v)
                    ntr = tr + (A.tactic(w, act),)
                    if v == items[i][1]:
                        out[i] = list(ntr); break
                    ctr += 1
                    heapq.heappush(pq[i], (g - float(row[a]), ctr, v, ntr))
    return out, exp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--budgets", default="16,64,256,1024")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--split", default="test")
    ap.add_argument("--dump_budget", type=int, default=64)
    a = ap.parse_args()
    dev = torch.device(a.device)
    budgets = [int(x) for x in a.budgets.split(",")]
    for run in a.runs:
        m, spec = load(run, dev)
        rng = random.Random(1)
        res, dump = {}, []
        for n, d in TP.EVAL:
            seed = TP.TEST_SEED * 1000 + 100 * n + d if a.split == "test" else 4242 + 100 * n + d
            items = TP.eval_set(a.split, n, d, 500 if a.split == "test" else 128, seed)
            for B in budgets:
                t0 = time.time()
                prs, exps = search(m, spec["arm"], items, B, dev, rng)
                k = f"{a.split}_n{n}d{d}_NBF_B{B}"
                res[k + "_solve"] = round(sum(p is not None for p in prs) / len(items), 4)
                res[k + "_opt"] = round(sum(p is not None and len(p) == d for p in prs) / len(items), 4)
                res[k + "_exp"] = round(sum(exps) / len(items), 1)
                res[k + "_s"] = round(time.time() - t0, 1)
                if B == a.dump_budget:
                    for (u, t, _), p in zip(items, prs):
                        if p is not None:
                            dump.append({"n": n, "d": d, "statement": A.statement(u, t, len(A.leaves(u))),
                                         "tactics": p, "repl_ok": None})
            print(run, n, d, {k: v for k, v in res.items() if f"n{n}d{d}_" in k and k.endswith("solve")}, flush=True)
        (Path(run) / f"search_{a.split}.json").write_text(json.dumps(res, indent=1))
        with open(Path(run) / "search_proofs.jsonl", "w") as f:
            for r in dump:
                f.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
