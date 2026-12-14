#!/usr/bin/env python3
"""Non-neural search baselines for the AC-monoid stage-1 test sets (atomic track, same action space as the policy).

- BFS: breadth-first search over legal rewrites (uniform prior), budget = node expansions.
- GBF-h: greedy best-first search with a hand-written heuristic h(u) = |S(u) Δ S(t)|, where S(x) is the multiset of
  atom-sets spanned by the internal nodes of x. h = 0 iff u = t up to the order of children, so it ignores
  commutation. This is a "symbolic expert" heuristic, not learned.
Reported per test cell: solved within budget, optimal-length solution (BFS always returns a shortest one), and
mean expansions. Budgets: 16, 64, 256, 1024, 4096 expansions. Compare: the policy's greedy decoding uses d
expansions; beam4 uses <= 4d model calls.
Usage: baseline_ac_search.py [--procs 32] [--split test]"""
import argparse
import collections
import heapq
import importlib.util
import json
import multiprocessing as mp
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
import lvr.prover_ac as A  # noqa: E402

spec = importlib.util.spec_from_file_location("tp", REPO / "scripts/train_prover_ac.py")
TP = importlib.util.module_from_spec(spec); spec.loader.exec_module(TP)
BUDGETS = (16, 64, 256, 1024, 4096)


def spans(x):
    out = collections.Counter()

    def rec(y):
        if isinstance(y, tuple):
            s = rec(y[0]) | rec(y[1]); out[s] += 1; return s
        return frozenset([y])
    rec(x)
    return out


def h(u, st):
    su = spans(u)
    return sum(((su - st) + (st - su)).values())


def bfs(u, t, budget):
    if u == t:
        return 0, 0
    seen, q, exp = {u: 0}, collections.deque([u]), 0
    while q and exp < budget:
        w = q.popleft(); exp += 1
        for _, v in A.moves(w):
            if v not in seen:
                seen[v] = seen[w] + 1
                if v == t:
                    return seen[v], exp
                q.append(v)
    return None, exp


def gbf(u, t, budget):
    st = spans(t)
    if u == t:
        return 0, 0
    g, pq, exp, c = {u: 0}, [(h(u, st), 0, u)], 0, 0
    while pq and exp < budget:
        _, _, w = heapq.heappop(pq); exp += 1
        for _, v in A.moves(w):
            if v not in g:
                g[v] = g[w] + 1
                if v == t:
                    return g[v], exp
                c += 1; heapq.heappush(pq, (h(v, st), c, v))
    return None, exp


def job(args):
    split, n, d, cnt, seed = args
    items = TP.eval_set(split, n, d, cnt, seed)
    res = {}
    for name, fn in (("BFS", bfs), ("GBFh", gbf)):
        for B in BUDGETS:
            sol = opt = 0; exps = 0
            for u, t, _ in items:
                L, e = fn(u, t, B); exps += e
                sol += L is not None; opt += L == d
            res[f"{split}_n{n}d{d}_{name}_B{B}_solve"] = round(sol / len(items), 4)
            res[f"{split}_n{n}d{d}_{name}_B{B}_opt"] = round(opt / len(items), 4)
            res[f"{split}_n{n}d{d}_{name}_B{B}_exp"] = round(exps / len(items), 1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=32)
    ap.add_argument("--split", default="test")
    a = ap.parse_args()
    if a.split == "test":
        jobs = [("test", n, d, 500, TP.TEST_SEED * 1000 + 100 * n + d) for n, d in TP.EVAL]
    else:
        jobs = [("dev", n, d, 128, 4242 + 100 * n + d) for n, d in TP.EVAL]
    out = {}
    with mp.Pool(a.procs) as p:
        for r in p.imap_unordered(job, jobs):
            out.update(r); print(len(out), flush=True)
    od = Path("/tmp/lvr-spongn/runs_prover/baseline_search"); od.mkdir(parents=True, exist_ok=True)
    (od / f"result_{a.split}.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    print("wrote", od / f"result_{a.split}.json")


if __name__ == "__main__":
    main()
