#!/usr/bin/env python3
"""Learning pilot 1 analysis (learning_pilot1_atomic_spec.md §4, §10 Clarification 1, §11 Clarification 2).
Written 30 Dec 2026 ~13:30 CET while the search wave was running, before any search count was looked at.

Solved = verified by the harness's independent file-level verification (m4_search `verified`).
Pairing: (theorem key, training seed). Keys = (file, decl_line) on the 710-theorem dev panel.
Coverage assertion (§10): every run has exactly the 710 panel keys, no duplicates, and exactly the 23-key prefix
fallback set (rows with "prefix": false). Any deviation -> exit 1 with a STOP message (analysis stops for review).

Contrasts (Delta = arm - ALL, pooled over seeds 1, 2; n = 1,420 pairs):
- ATOM-M vs ALL: the frozen primary. Under §11 both ATOM-M fits are "guard-triggered" if flagged so (default yes):
  the contrast is then printed as EXPLORATORY, never as the primary verdict.
- ATOM-4p vs ALL: secondary, "learns as well with less compute" iff the lower end of the exact 95% CI on the pooled
  paired rate difference > -2 points AND Delta >= -1 point in each seed.
Exact test: two-sided binomial (McNemar) on discordant pairs. Exact 95% CI on the paired difference: Clopper-Pearson
on b/(b+c), mapped to (b+c)(2p-1)/n (conditional on the discordant count).
Descriptive: per-seed counts; anytime verified at <= 4/8/16/32 expansions and overall; search-solved vs verified gap;
clock-cut share (unsolved, wall >= 0.98 * 600 s, fewer than 160 calls run; flag > 10%); sensitivity on the 687
prefix-state keys; file-cluster bootstrap (231 files, 4,000 resamples, seed 0) 95% interval of pooled Delta.
Output: aggregates only (JSON on stdout). Usage: lp_pilot1_analyze.py [--atomm-ok]"""
import json, random, sys, glob
from math import comb
from pathlib import Path
import os
L = Path(os.environ.get("LP1_SEARCH", "/tmp/lvr-spongn/learnpilots/search")); P = Path("/home/c/spongn/lvr_share/pilot1")
PANEL = {tuple(k) for k in json.load(open(P / "panel_searchable_710.json"))}
FALLB = {tuple(k) for k in json.load(open(P / "panel_prefix_fallbacks.json"))}
assert len(PANEL) == 710 and len(FALLB) == 23 and FALLB <= PANEL
GUARD = "--atomm-ok" not in sys.argv
MAXS, MAXC = 600, 160

def load(run):
    rows = {}
    for f in sorted(glob.glob(str(L / run / "results_*.jsonl"))):
        for l in open(f):
            x = json.loads(l); k = (x["file"], x["decl_line"])
            if k in rows: sys.exit(f"STOP: duplicate key in {run}")
            rows[k] = x
    if set(rows) != PANEL: sys.exit(f"STOP: {run} has {len(rows)} keys, panel mismatch {len(set(rows) ^ PANEL)}")
    fb = {k for k, x in rows.items() if x.get("prefix") is False}
    if fb != FALLB: sys.exit(f"STOP: {run} fallback set differs ({len(fb)} vs 23)")
    return rows

def ver(x, B=None): return bool(x.get("verified")) and (B is None or x.get("exp", 1e9) <= B)

def binom_p(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c); return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)

def cp(k, n, a=0.05):                                   # Clopper-Pearson by bisection on the binomial tail
    def tail_ge(p): return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))
    def tail_le(p): return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, k + 1))
    def solve(f, target, lo, hi, inc):
        for _ in range(100):
            m = (lo + hi) / 2
            if (f(m) < target) == inc: lo = m
            else: hi = m
        return (lo + hi) / 2
    lo = 0.0 if k == 0 else solve(tail_ge, a / 2, 0.0, 1.0, True)
    hi = 1.0 if k == n else solve(tail_le, a / 2, 0.0, 1.0, False)
    return lo, hi

def contrast(A, B, keys):
    """A, B: {seed: rows}. Returns pooled and per-seed paired statistics of A - B on keys."""
    out = {"per_seed": {}}; b = c = 0; n = 0; pairs = []
    for s in (1, 2):
        bs = sum(ver(A[s][k]) and not ver(B[s][k]) for k in keys)
        cs = sum(ver(B[s][k]) and not ver(A[s][k]) for k in keys)
        out["per_seed"][s] = {"A": sum(ver(A[s][k]) for k in keys), "B": sum(ver(B[s][k]) for k in keys),
                              "A_only": bs, "B_only": cs, "delta_pts": round(100 * (bs - cs) / len(keys), 2)}
        b += bs; c += cs; n += len(keys)
        pairs += [(k[0], ver(A[s][k]) - ver(B[s][k])) for k in keys]
    D = b + c; lo, hi = cp(b, D) if D else (0.5, 0.5)
    out.update({"pairs": n, "A_only": b, "B_only": c, "delta": b - c, "delta_pts": round(100 * (b - c) / n, 2),
                "p_exact": round(binom_p(b, c), 4),
                "ci95_pts": [round(100 * D * (2 * lo - 1) / n, 2), round(100 * D * (2 * hi - 1) / n, 2)]})
    files = sorted({f for f, _ in pairs}); byf = {f: [] for f in files}
    for f, d in pairs: byf[f].append(d)
    rng = random.Random(0); bs_ = []
    for _ in range(4000):
        smp = [rng.choice(files) for _ in files]; tot = sum(sum(byf[f]) for f in smp); m = sum(len(byf[f]) for f in smp)
        bs_.append(100 * tot / m)
    bs_.sort(); out["file_boot95_pts"] = [round(bs_[100], 2), round(bs_[3899], 2)]; out["files"] = len(files)
    return out

ARMS = {"ALL": "lp1_all_s{}", "ATOM-M": "lp1_atomm_s{}", "ATOM-4p": "lp1_atom4p_s{}"}
R = {a: {s: load(t.format(s)) for s in (1, 2)} for a, t in ARMS.items()}
keys = sorted(PANEL); keys_pref = sorted(PANEL - FALLB)
res = {"panel": len(keys), "prefix_keys": len(keys_pref), "fallbacks": len(FALLB), "atomm_guard_triggered": GUARD,
       "runs": {}}
for a in ARMS:
    for s in (1, 2):
        rows = R[a][s]
        unsolved = [x for x in rows.values() if not x["solved"]]
        cut = sum(x["s"] >= 0.98 * MAXS and x["stats"].get("run", 0) < MAXC for x in unsolved)
        res["runs"][f"{a}_s{s}"] = {
            "search_solved": sum(x["solved"] for x in rows.values()),
            "verified": sum(ver(x) for x in rows.values()),
            "verify_fail": sum(x["solved"] and not ver(x) for x in rows.values()),
            "anytime_verified": {B: sum(ver(x, B) for x in rows.values()) for B in (4, 8, 16, 32)},
            "verified_prefix687": sum(ver(rows[k]) for k in keys_pref),
            "clock_cut": cut, "clock_cut_share": round(cut / len(rows), 4), "clock_cut_flag": cut / len(rows) > 0.10}
for name, arm in (("ATOM-M_vs_ALL", "ATOM-M"), ("ATOM-4p_vs_ALL", "ATOM-4p")):
    res[name] = contrast(R[arm], R["ALL"], keys)
    res[name + "_prefix687"] = contrast(R[arm], R["ALL"], keys_pref)
pm = res["ATOM-M_vs_ALL"]
if GUARD:
    res["primary"] = "NOT AVAILABLE under the frozen §5 rule (both ATOM-M fits guard-triggered, §11); ATOM-M vs ALL is exploratory"
else:
    both = all(pm["per_seed"][s]["delta_pts"] > 0 for s in (1, 2)); neg = all(pm["per_seed"][s]["delta_pts"] < 0 for s in (1, 2))
    res["primary"] = ("ATOM-M proves more" if pm["p_exact"] < 0.05 and pm["delta"] > 0 and both else
                      "ATOM-M proves less" if pm["p_exact"] < 0.05 and pm["delta"] < 0 and neg else "no detectable difference")
s4 = res["ATOM-4p_vs_ALL"]
res["secondary"] = ("learns as well with less compute" if s4["ci95_pts"][0] > -2 and
                    all(s4["per_seed"][s]["delta_pts"] >= -1 for s in (1, 2)) else "not shown")
print(json.dumps(res, indent=1))
