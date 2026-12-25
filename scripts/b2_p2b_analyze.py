#!/usr/bin/env python3
"""B2 Phase IIb analysis (B2_phaseIIb_prereg.md, frozen; written 25 Dec before any Phase IIb outcome existed).
Derived from b2_p2_analyze.py; adds size 42Mc (data-scaled 16k-step bases, tags p2b_42M_*), the G3b gate and the
base over-training flag (final dev NLL > min over evaluated steps + 0.01, either seed).
Same definitions as b2_rep_analyze.py: 710 dev, solved = verified within 32 expansions, paired by theorem and search
seed 11/12, U = dev symbolic | A0 proofs. Per size z in {10M, 42M}: delta = B-samp - A+x over training seeds 1, 2
(tags p2_{z}_{Ax|Bsamp}_s{s}_sd{sd}); two-stage bootstrap (theorems, then training seeds), 2,000 resamples, 90%.
G3 at 42M: delta > 0 AND lower 90% bound > -2 -> "scale-robust", else "not scale-robust". 10M reported, no gate.
5M trend point: Phase I + replication tags p1_{Ax|Bsamp}_s{1,2,3}_sd{11,12} (same statistics).
Clock cut: unsolved, fewer than 32 expansions and wall time >= 98% of max_s (600 s at 5M, 1,800 s at 10M/42M).
Label (pre-declared 24 Dec, 9a258f2): the 42M bases are over-trained (final dev NLL above their 20k value).
Incomplete 42M (seed 1 only under the stop rule) -> no G3 verdict.
Usage: b2_p2_analyze.py [OUT_JSON]"""
import glob, json, random, sys
from pathlib import Path
EV = Path("/tmp/lvr-spongn/runs_b2/eval"); SD = (11, 12)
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
SIZES = {"5M": ("p1_{a}_s{s}_sd{sd}", (1, 2, 3), 600), "10M": ("p2_10M_{a}_s{s}_sd{sd}", (1, 2), 1800),
         "42M": ("p2_42M_{a}_s{s}_sd{sd}", (1, 2), 1800), "42Mc": ("p2b_42M_{a}_s{s}_sd{sd}", (1, 2), 1800)}
def boot(ma, mc, S, n=2000):
    rng = random.Random(0); N = len(keys); out = []
    for _ in range(n):
        ss = [rng.choice(S) for _ in S]; idx = [rng.randrange(N) for _ in range(N)]
        out.append(sum(sum(ma[s][i] - mc[s][i] for i in idx) for s in ss) / len(S))
    out.sort(); return out[int(0.05 * n)], out[int(0.95 * n)]
res = {"n_theorems": len(keys), "union_U": len(U & set(keys)), "sizes": {}}
for z, (pat, S, maxs) in SIZES.items():
    runs = {a: {(s, sd): load(pat.format(a=a, s=s, sd=sd)) for s in S for sd in SD} for a in ("Ax", "Bsamp")}
    done = [s for s in S if all(runs[a][(s, sd)] is not None for a in runs for sd in SD)]
    if not done: res["sizes"][z] = {"complete": False, "seeds_done": []}; continue
    Sd = tuple(done)
    def mat(a, beyond=False):
        return {s: [sum(solved(runs[a][(s, sd)][k]) and (not beyond or k not in U) for sd in SD) / 2 for k in keys] for s in Sd}
    ma, mc, mb, mcb = mat("Bsamp"), mat("Ax"), mat("Bsamp", True), mat("Ax", True)
    ds = {s: sum(ma[s]) - sum(mc[s]) for s in Sd}; d = sum(ds.values()) / len(Sd)
    dbs = {s: sum(mb[s]) - sum(mcb[s]) for s in Sd}; db = sum(dbs.values()) / len(Sd)
    ci = boot(ma, mc, Sd)
    cut = {a: sum(1 for s in Sd for sd in SD for k in keys
                  if not solved(runs[a][(s, sd)][k]) and runs[a][(s, sd)][k].get("exp", 32) < 32
                  and runs[a][(s, sd)][k].get("s", 0) >= 0.98 * maxs) / (len(Sd) * len(SD) * len(keys)) for a in runs}
    r = {"complete": len(Sd) == len(S), "seeds_done": list(Sd),
         "solves": {a: {s: sum(m[s]) for s in Sd} for a, m in (("Bsamp", ma), ("Ax", mc))},
         "delta_by_seed": ds, "delta_pooled": d, "ci90": ci, "beyond_by_seed": dbs, "beyond_pooled": db,
         "ci90_beyond": boot(mb, mcb, Sd), "clock_cut_frac": cut}
    if z == "42M":
        r["G3"] = ("scale-robust" if d > 0 and ci[0] > -2 else "not scale-robust") if r["complete"] else "incomplete: no verdict"
        r["label"] = "over-trained 42M base (final dev NLL .6238/.6341 vs .6009/.6053 at 20k)"
    if z == "42Mc":
        r["G3b"] = ("scale-robust" if d > 0 and ci[0] > -2 else "not scale-robust") if r["complete"] else "incomplete: no verdict"
    res["sizes"][z] = r
flag = {}
for s_ in (1, 2):
    try:
        nl = [json.loads(l)["dev_nll_char"] for l in open(f"/tmp/lvr-spongn/runs_b2/p2b/logs/base42_s{s_}.log") if l.startswith('{"step"')]
        flag[s_] = {"final": nl[-1], "min": min(nl), "overtrained": nl[-1] > min(nl) + 0.01}
    except (OSError, ValueError, IndexError):
        flag[s_] = None
res["base42c"] = flag
res["trend_delta"] = {z: res["sizes"][z].get("delta_pooled") for z in SIZES}
print(json.dumps(res, indent=1))
if len(sys.argv) > 1: Path(sys.argv[1]).write_text(json.dumps(res, indent=1) + "\n")
