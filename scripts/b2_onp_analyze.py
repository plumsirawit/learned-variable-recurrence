#!/usr/bin/env python3
"""B2 on-policy analysis (B2_onpolicy_prereg.md, frozen; written 26 Dec before any on-policy run).
Same definitions as b2_p2b_analyze.py (710 dev, solved = verified within 32 expansions, paired by theorem and search
seed 11/12, U = dev symbolic | A0 proofs, two-stage bootstrap over theorems then training seeds 1, 2, 2,000 resamples,
90%). Arms on the clean 16k 42M bases: Bonp (tags onp_42M_Bonp_s{s}_sd{sd}), Bsamp and Ax (Phase IIb tags
p2b_42M_{Bsamp|Ax}_s{s}_sd{sd}).
Primary H-onp: d = Bonp - Bsamp. "on-policy better" if the lower 90% bound > 0; "no worse" if lower bound > -2 (and not
better); "worse" otherwise. Secondary (reported): Bonp - Ax, with the G3b rule (d > 0 and lower bound > -2).
Usage: b2_onp_analyze.py [OUT_JSON]"""
import glob, json, random, sys
from pathlib import Path
EV = Path("/tmp/lvr-spongn/runs_b2/eval"); SD = (11, 12); S = (1, 2)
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
PAT = {"Bonp": "onp_42M_Bonp_s{s}_sd{sd}", "Bsamp": "p2b_42M_Bsamp_s{s}_sd{sd}", "Ax": "p2b_42M_Ax_s{s}_sd{sd}"}
runs = {a: {(s, sd): load(p.format(s=s, sd=sd)) for s in S for sd in SD} for a, p in PAT.items()}
ok = {a: all(v is not None for v in R.values()) for a, R in runs.items()}
def mat(a, beyond=False):
    return {s: [sum(solved(runs[a][(s, sd)][k]) and (not beyond or k not in U) for sd in SD) / 2 for k in keys] for s in S}
def boot(ma, mc, n=2000):
    rng = random.Random(0); N = len(keys); out = []
    for _ in range(n):
        ss = [rng.choice(S) for _ in S]; idx = [rng.randrange(N) for _ in range(N)]
        out.append(sum(sum(ma[s][i] - mc[s][i] for i in idx) for s in ss) / len(S))
    out.sort(); return out[int(0.05 * n)], out[int(0.95 * n)]
res = {"n_theorems": len(keys), "union_U": len(U & set(keys)), "complete": ok, "comparisons": {}}
for a, c, rule in (("Bonp", "Bsamp", "H-onp"), ("Bonp", "Ax", "G3b-rule")):
    if not (ok[a] and ok[c]): res["comparisons"][f"{a}_vs_{c}"] = {"complete": False}; continue
    ma, mc, mb, mcb = mat(a), mat(c), mat(a, True), mat(c, True)
    ds = {s: sum(ma[s]) - sum(mc[s]) for s in S}; d = sum(ds.values()) / len(S)
    dbs = {s: sum(mb[s]) - sum(mcb[s]) for s in S}; db = sum(dbs.values()) / len(S)
    ci = boot(ma, mc)
    if rule == "H-onp": v = "on-policy better" if ci[0] > 0 else "no worse" if ci[0] > -2 else "worse"
    else: v = "PASS" if d > 0 and ci[0] > -2 else "FAIL"
    res["comparisons"][f"{a}_vs_{c}"] = {"complete": True, "solves": {a: {s: sum(ma[s]) for s in S}, c: {s: sum(mc[s]) for s in S}},
        "delta_by_seed": ds, "delta_pooled": d, "ci90": ci, "beyond_by_seed": dbs, "beyond_pooled": db,
        "ci90_beyond": boot(mb, mcb), "verdict": v}
print(json.dumps(res, indent=1))
if len(sys.argv) > 1: Path(sys.argv[1]).write_text(json.dumps(res, indent=1) + "\n")
