#!/usr/bin/env python3
"""F2 (rename + shuffle augmentation) verified dev-panel search analysis, F2_rename_shuffle_spec.md §4.
Written 31 Dec 2026 ~16:00 CET by Science (Fred, swart) before any F2 search ran (the A1 checkpoints did not exist
yet). Statistics copied from lp_pilot2_analyze.py via f4_analyze.py (same pairing, 710-key coverage assertion incl.
the 23 prefix fallbacks, exact McNemar, conditional Clopper-Pearson CI, file cluster bootstrap).
Arms (2 training seeds): A0 = fo1_B_rinj_s{s} (F1's B, shared per the spec), A1 = fo2_A1_rinj_s{s} (p = 0.5).
Search rule (spec §4): "helps" iff pooled delta > 0, exact p < 0.05 and delta > 0 in both seeds; "harms (search)" iff
pooled delta < 0 with p < 0.05; otherwise "no detectable difference (search)". The NLL arm of the harm rule
(original-dev NLL worse by > 0.01 in both seeds with search delta <= 0) is applied in the report from Zahedi's
fo_summary.json. Descriptive: A0 vs Pilot 1 ALL r = 3 (lp1_all_s{s}; different data view and trainer, context only).
Output: aggregates only (JSON on stdout).
"""
import json, random, sys, glob, os
from math import comb
from pathlib import Path

L = Path(os.environ.get("F2_SEARCH", "/tmp/lvr-spongn/learnpilots/f2")); LP = Path("/tmp/lvr-spongn/learnpilots/search"); P = Path("/home/c/spongn/lvr_share/pilot1")
PANEL = {tuple(k) for k in json.load(open(P / "panel_searchable_710.json"))}
FALLB = {tuple(k) for k in json.load(open(P / "panel_prefix_fallbacks.json"))}
assert len(PANEL) == 710 and len(FALLB) == 23 and FALLB <= PANEL
MAXS, MAXC = 600, 160


def load(run, root=None):
    """Rows of a complete run, None if absent or incomplete (< 710 rows); STOP on any coverage defect."""
    fs = sorted(glob.glob(str((root or L) / run / "results_*.jsonl")))
    if not fs:
        return None
    rows = {}
    for f in fs:
        for l in open(f):
            x = json.loads(l); k = (x["file"], x["decl_line"])
            if k in rows: sys.exit(f"STOP: duplicate key in {run}")
            rows[k] = x
    if len(rows) < len(PANEL) and set(rows) <= PANEL:
        return None                                        # still running
    if set(rows) != PANEL: sys.exit(f"STOP: {run} has {len(rows)} keys, panel mismatch {len(set(rows) ^ PANEL)}")
    fb = {k for k, x in rows.items() if x.get("prefix") is False}
    if fb != FALLB: sys.exit(f"STOP: {run} fallback set differs ({len(fb)} vs 23)")
    return rows


def ver(x, B=None): return bool(x.get("verified")) and (B is None or x.get("exp", 1e9) <= B)


def binom_p(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c); return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def cp(k, n, a=0.05):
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


def contrast(A, B, keys, seeds):
    out = {"per_seed": {}}; b = c = 0; n = 0; pairs = []
    for s in seeds:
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




RUNS = {"A0": "fo1_B_rinj_s{}", "A1": "fo2_A1_rinj_s{}"}
R = {a: {s: load(t.format(s)) for s in (1, 2)} for a, t in RUNS.items()}
keys = sorted(PANEL); keys_pref = sorted(PANEL - FALLB)
res = {"written_before_data": "2026-12-31 ~16:00 CET", "panel": len(keys), "runs": {}, "incomplete_or_not_run": []}
for a, t in RUNS.items():
    for s in (1, 2):
        rows = R[a][s]
        if rows is None:
            res["incomplete_or_not_run"].append(t.format(s)); continue
        unsolved = [x for x in rows.values() if not x["solved"]]
        cut = sum(x["s"] >= 0.98 * MAXS and x["stats"].get("run", 0) < MAXC for x in unsolved)
        res["runs"][t.format(s)] = {
            "verified": sum(ver(x) for x in rows.values()),
            "search_solved": sum(x["solved"] for x in rows.values()),
            "verify_fail": sum(x["solved"] and not ver(x) for x in rows.values()),
            "anytime_verified": {B: sum(ver(x, B) for x in rows.values()) for B in (4, 8, 16, 32)},
            "verified_prefix687": sum(ver(rows[k]) for k in keys_pref),
            "clock_cut": cut, "clock_cut_share": round(cut / len(rows), 4), "clock_cut_flag": cut / len(rows) > 0.10,
            "wall_h_sum": round(sum(x["s"] for x in rows.values()) / 3600, 2),
            "lean_calls_sum": sum(x["stats"].get("run", 0) for x in rows.values())}
if all(R[a][s] is not None for a in RUNS for s in (1, 2)):
    h = contrast(R["A1"], R["A0"], keys, (1, 2)); res["A1_vs_A0"] = h
    res["A1_vs_A0_prefix687"] = contrast(R["A1"], R["A0"], keys_pref, (1, 2))
    ps = [h["per_seed"][s]["delta_pts"] for s in (1, 2)]
    res["search_verdict"] = ("helps" if h["p_exact"] < 0.05 and h["delta"] > 0 and min(ps) > 0 else
                             "harms (search)" if h["p_exact"] < 0.05 and h["delta"] < 0 else
                             "no detectable difference (search)")
else:
    res["A1_vs_A0"] = "not run / incomplete"
print(json.dumps(res, indent=1))
