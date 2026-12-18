#!/usr/bin/env python3
"""P2 locked-test analysis (reports/prover/p2_protocol.md, Measures/Test): per track, verified solved counts with
Wilson 95% CIs for v1, C and EI-r2, and exact two-sided McNemar tests EI-r2 vs C (headline) and EI-r2 vs v1.
Only theorems searched by all three policies of a track are compared. Usage: p2_test_analysis.py [test_final]"""
import glob, json, math, os, sys
D = "/tmp/lvr-spongn/runs_p2/" + (sys.argv[1] if len(sys.argv) > 1 else "test_final")
ARMS = {"atomic": {"v1": "tg_atomic_v1", "C": "p2C_atomic_lr0.0001", "EI2": "p2EI2_atomic_lr0.0003"},
        "auto": {"v1": "tg_auto_v1", "C": "p2C_auto_lr0.0003", "EI2": "p2EI2_auto_lr5e-05"}}


def load(d):
    out = {}
    for f in glob.glob(f"{d}/results_*.jsonl"):
        for l in open(f):
            r = json.loads(l); out[(r["file"], r["decl_line"])] = bool(r.get("verified"))
    return out


def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (100 * (c - h), 100 * (c + h))


def mcnemar(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


for tr, arms in ARMS.items():
    R = {a: load(f"{D}/{tr}_{p}") for a, p in arms.items() if os.path.isdir(f"{D}/{tr}_{p}")}
    if not R: continue
    done = {a: os.path.exists(f"{D}/{tr}_{arms[a]}/DONE") for a in R}
    common = set.intersection(*(set(r) for r in R.values()))
    n = len(common)
    print(f"\n{tr}: {n} theorems searched by all of {list(R)} (DONE: {done})")
    for a, r in R.items():
        k = sum(r[t] for t in common); lo, hi = wilson(k, n)
        print(f"  {a:4s} verified {k:4d} / {n}  = {100*k/max(n,1):5.2f}%  CI [{lo:.2f}, {hi:.2f}]")
    for x, y in [("EI2", "C"), ("EI2", "v1"), ("C", "v1")]:
        if x in R and y in R:
            b = sum(R[x][t] and not R[y][t] for t in common); c = sum(R[y][t] and not R[x][t] for t in common)
            print(f"  {x} vs {y}: only {x} {b}, only {y} {c}, McNemar exact p = {mcnemar(b, c):.4f}")
