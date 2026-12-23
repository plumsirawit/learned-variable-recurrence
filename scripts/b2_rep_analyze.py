#!/usr/bin/env python3
"""B2 replication analysis (B2_replication_prereg.md, frozen; written before any seed-3 outcome was read, 23 Dec).
Same definitions as b2_phase1_analyze.py (32 expansions, paired by theorem and search seed 11/12, U = dev symbolic |
A0 proofs), over training seeds 1, 2, 3. G2 for B-samp vs A+x: seed-3 delta > 0 AND pooled 3-seed delta >= +4 AND
pooled beyond-U delta >= +2. B-set vs B-samp: promoted only if seed-3 delta > 0 and pooled delta >= +4 (reported).
A+x vs A reported. Two-stage bootstrap (theorems, then the 3 training seeds), 2,000 resamples, 90%.
Usage: b2_rep_analyze.py [OUT_JSON]"""
import glob, json, random, sys
from pathlib import Path
EV = Path("/tmp/lvr-spongn/runs_b2/eval"); S = (1, 2, 3); SD = (11, 12)
def load(tag):
    d = EV / tag
    if not (d / "DONE").exists(): return None
    r = {}
    for f in glob.glob(str(d / "results_*.jsonl")):
        for l in open(f):
            x = json.loads(l); r[(x["file"], x["decl_line"])] = x
    return r
def solved(x, B=32): return bool(x.get("verified")) and x.get("exp", 99) <= B
A0 = [load(f"A0_D4s{s}_sd{sd}") for s in (1, 2) for sd in SD]
keys = sorted(set.intersection(*[set(v) for v in A0]))
sym = set()
for f in glob.glob("/tmp/lvr-spongn/runs_b2/sym_dev/results_*.jsonl"):
    for l in open(f):
        x = json.loads(l)
        if x.get("verified"): sym.add((x["file"], x["decl_line"]))
U = sym | {k for v in A0 for k in keys if solved(v[k])}
runs = {}
for a in ("A", "Ax", "Bsamp", "Bset"):
    R = {(s, sd): load(f"p1_{a}_s{s}_sd{sd}") for s in S for sd in SD}
    runs[a] = R if all(v is not None for v in R.values()) else None
def mat(a, beyond=False):
    return {s: [sum(solved(runs[a][(s, sd)][k]) and (not beyond or k not in U) for sd in SD) / 2 for k in keys] for s in S}
def boot(ma, mc, n=2000, rng=random.Random(0)):
    N = len(keys); out = []
    for _ in range(n):
        ss = [rng.choice(S) for _ in S]; idx = [rng.randrange(N) for _ in range(N)]
        out.append(sum(sum(ma[s][i] - mc[s][i] for i in idx) for s in ss) / len(S))
    out.sort(); return out[int(0.05 * n)], out[int(0.95 * n)]
res = {"n_theorems": len(keys), "union_U": len(U & set(keys)), "seeds": list(S), "comparisons": {}}
for a, c, rule in (("Bsamp", "Ax", "G2"), ("Bset", "Bsamp", "promote"), ("Ax", "A", "reported")):
    if runs[a] is None or runs[c] is None:
        res["comparisons"][f"{a}_vs_{c}"] = {"complete": False}; continue
    ma, mc, mb, mcb = mat(a), mat(c), mat(a, True), mat(c, True)
    ds = {s: sum(ma[s]) - sum(mc[s]) for s in S}; d = sum(ds.values()) / len(S)
    dbs = {s: sum(mb[s]) - sum(mcb[s]) for s in S}; db = sum(dbs.values()) / len(S)
    if rule == "G2": v = "PASS" if ds[3] > 0 and d >= 4 and db >= 2 else "FAIL"
    elif rule == "promote": v = "PROMOTE" if ds[3] > 0 and d >= 4 else "not promoted"
    else: v = "reported"
    res["comparisons"][f"{a}_vs_{c}"] = {"complete": True, "solves": {a: {s: sum(ma[s]) for s in S}, c: {s: sum(mc[s]) for s in S}},
        "delta_by_seed": ds, "delta_pooled": d, "beyond_by_seed": dbs, "beyond_pooled": db,
        "ci90": boot(ma, mc), "ci90_beyond": boot(mb, mcb), "verdict": v}
print(json.dumps(res, indent=1))
if len(sys.argv) > 1: Path(sys.argv[1]).write_text(json.dumps(res, indent=1) + "\n")
