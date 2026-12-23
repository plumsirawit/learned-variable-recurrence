#!/usr/bin/env python3
"""B2 Phase I analysis (B2_phaseI_prereg.md §5, frozen): per arm vs its primary control, paired by theorem and
search seed. Delta = mean over (2 training seeds x 2 search seeds) of paired solve differences at 32 expansions
(also 8, 16 from exp). Beyond symbolic: solves outside U = dev symbolic control (portfolio+grind) | A0 proofs (any
A0 run). Two-stage bootstrap (theorems, then training seeds), 2,000 resamples, 90% interval. G1 rule applied only to
complete arms. Usage: b2_phase1_analyze.py [OUT_JSON]"""
import glob, json, random, sys
from pathlib import Path
EV = Path("/tmp/lvr-spongn/runs_b2/eval")
CTRL = {"Ax": "A", "Bsamp": "Ax", "Bset": "Bsamp", "C": "Ax", "Cnosym": "Ax", "E": "A", "Dtraj": "A", "Dmin": "A"}
ARMS = ["A", "Ax", "Bsamp", "Bset", "C", "Cnosym", "E", "Dtraj", "Dmin"]
def load(tag):
    d = EV / tag
    if not (d / "DONE").exists(): return None
    r = {}
    for f in glob.glob(str(d / "results_*.jsonl")):
        for l in open(f):
            x = json.loads(l); r[(x["file"], x["decl_line"])] = x
    return r
def solved(x, B=32): return bool(x.get("verified")) and x.get("exp", 99) <= B
A0 = {(s, sd): load(f"A0_D4s{s}_sd{sd}") for s in (1, 2) for sd in (11, 12)}
keys = sorted(set.intersection(*[set(v) for v in A0.values()]))
sym = set()
for f in glob.glob("/tmp/lvr-spongn/runs_b2/sym_dev/results_*.jsonl"):
    for l in open(f):
        x = json.loads(l)
        if x.get("verified"): sym.add((x["file"], x["decl_line"]))
U = sym | {k for v in A0.values() for k in keys if solved(v[k])}
runs = {}
for a in ARMS:
    R = {(s, sd): load(f"p1_{a}_s{s}_sd{sd}") for s in (1, 2) for sd in (11, 12)}
    runs[a] = R if all(v is not None for v in R.values()) else None
runs["A0"] = A0
def mat(a, B=32, beyond=False):     # [seed][theorem] -> mean over search seeds of solved
    return {s: [sum(solved(runs[a][(s, sd)][k], B) and (not beyond or k not in U) for sd in (11, 12)) / 2 for k in keys] for s in (1, 2)}
def boot(ma, mc, n=2000, rng=random.Random(0)):
    N = len(keys); out = []
    for _ in range(n):
        ss = [rng.choice((1, 2)) for _ in (1, 2)]; idx = [rng.randrange(N) for _ in range(N)]
        out.append(sum(sum(ma[s][i] - mc[s][i] for i in idx) for s in ss) / 2)
    out.sort(); return out[int(0.05 * n)], out[int(0.95 * n)]
res = {"n_theorems": len(keys), "symbolic_dev": len(sym & set(keys)), "union_U": len(U & set(keys)), "arms": {}}
for a in ARMS + ["A0"]:
    if runs[a] is None: res["arms"][a] = {"complete": False}; continue
    e = {"complete": True, "solves": {B: {s: sum(mat(a, B)[s]) for s in (1, 2)} for B in (8, 16, 32)},
         "beyond_U": {s: sum(mat(a, 32, True)[s]) for s in (1, 2)}}
    c = CTRL.get(a, "A0" if a == "A" else None)
    if c and runs.get(c):
        ma, mc = mat(a), mat(c); mb, mcb = mat(a, 32, True), mat(c, 32, True)
        ds = {s: sum(ma[s]) - sum(mc[s]) for s in (1, 2)}; d = sum(ds.values()) / 2
        db = sum(sum(mb[s]) - sum(mcb[s]) for s in (1, 2)) / 2
        gained = sum(1 for s in (1, 2) for i in range(len(keys)) if ma[s][i] > mc[s][i]) / 2
        lost = sum(1 for s in (1, 2) for i in range(len(keys)) if ma[s][i] < mc[s][i]) / 2
        if a == "A": g1 = "reported only (vs A0)"
        elif d >= 4 and db >= 2 and min(ds.values()) > 0: g1 = "PROMOTE"
        elif d <= 0 or db <= 0: g1 = "FUTILITY"
        else: g1 = "unresolved"
        e.update({"control": c, "delta": d, "delta_by_seed": ds, "delta_beyond": db, "ci90": boot(ma, mc),
                  "ci90_beyond": boot(mb, mcb), "theorems_gained_mean": gained, "theorems_lost_mean": lost, "G1": g1})
    res["arms"][a] = e
print(json.dumps(res, indent=1))
if len(sys.argv) > 1: Path(sys.argv[1]).write_text(json.dumps(res, indent=1) + "\n")
