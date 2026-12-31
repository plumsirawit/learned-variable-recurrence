#!/usr/bin/env python3
"""Learning pilot 2 + Probe 1 A2 analysis (learning_pilot2_depth_spec.md §6; probe1_rsweep_spec.md §2, §4).
Written 31 Dec 2026 ~02:25 CET by Science (Fred, swart), while wave 1 was finishing, before any Pilot 2 / A2 search
count was looked at. Statistics are copied from lp_pilot1_analyze.py (same pairing, coverage assertion, exact
McNemar, conditional Clopper-Pearson CI, 231-file cluster bootstrap); that script runs on import, hence the copy.

Solved = cold-verified (m4_search `verified`). Pairing = (panel key, training seed); 710 keys per run.
Coverage assertion: every run present has exactly the 710 panel keys, no duplicates, and exactly Pilot 1's 23-key
prefix-fallback set. Any deviation -> exit 1 (STOP, analysis held for review).

Contrasts (each only if all its runs are complete; otherwise reported "not run / incomplete"):
- H-D1 (primary, 2 seeds): DC-inj at r = 12 (lp2_dc_s{s}_r12_t12) vs C3 at r = 3 (lp2_c3_s{s}_b_t3).
  "depth training helps": p < 0.05, pooled Delta > 0, Delta > 0 in both seeds; "hurts": mirror; else no difference.
- Stabilizer separation (descriptive, seed 1): C3-inj r = 3 (lp2_c3i_s1_b_t3) vs C3 s1 r = 3.
- DC-inj s1 at r = 3 vs r = 12 and vs C3 s1 (descriptive, seed 1; lp2_dc_s1_r12_t3).
- Continued-training check (descriptive): C3 r = 3 vs its base, Pilot 1 ALL r = 3 (lp1_all_s{s}) - spec §9.8 caveat.
- Probe 1 A2 (2 seeds): Pilot 1 ALL at r = 6 (lp1_all_s{s}_t6) vs r = 3 (lp1_all_s{s}); paired Delta, exact p, CI.
  Descriptive FLOP note: r = 6 costs 1.75x r = 3 generation; break-even about +3.3 points (probe1 report).
Per run: verified, search-solved, verify failures, anytime verified at <= 4/8/16/32 expansions, clock-cut share
(flag > 10%), wall-clock and Lean-call totals. Output: aggregates only (JSON on stdout).
"""
import json, random, sys, glob, os
from math import comb
from pathlib import Path

L = Path(os.environ.get("LP_SEARCH", "/tmp/lvr-spongn/learnpilots/search")); P = Path("/home/c/spongn/lvr_share/pilot1")
PANEL = {tuple(k) for k in json.load(open(P / "panel_searchable_710.json"))}
FALLB = {tuple(k) for k in json.load(open(P / "panel_prefix_fallbacks.json"))}
assert len(PANEL) == 710 and len(FALLB) == 23 and FALLB <= PANEL
MAXS, MAXC = 600, 160


def load(run):
    """Rows of a complete run, None if absent or incomplete (< 710 rows); STOP on any coverage defect."""
    fs = sorted(glob.glob(str(L / run / "results_*.jsonl")))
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


RUNS = {"DC12": "lp2_dc_s{}_r12_t12", "C3": "lp2_c3_s{}_b_t3", "C3inj": "lp2_c3i_s{}_b_t3", "DC3": "lp2_dc_s{}_r12_t3",
        "ALL3": "lp1_all_s{}", "ALL6": "lp1_all_s{}_t6"}
R = {a: {s: load(t.format(s)) for s in (1, 2)} for a, t in RUNS.items()}
keys = sorted(PANEL); keys_pref = sorted(PANEL - FALLB)
res = {"written_before_data": "2026-12-31 ~02:25 CET", "panel": len(keys), "runs": {}, "incomplete_or_not_run": []}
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


def have(a, seeds): return all(R[a][s] is not None for s in seeds)


def add(name, a, b, seeds):
    if have(a, seeds) and have(b, seeds):
        res[name] = contrast(R[a], R[b], keys, seeds)
        res[name + "_prefix687"] = contrast(R[a], R[b], keys_pref, seeds)
    else:
        res[name] = "not run / incomplete"


add("HD1_DC12_vs_C3", "DC12", "C3", (1, 2))
if isinstance(res["HD1_DC12_vs_C3"], dict):
    h = res["HD1_DC12_vs_C3"]; ps = [h["per_seed"][s]["delta_pts"] for s in (1, 2)]
    res["HD1_verdict"] = ("depth training helps" if h["p_exact"] < 0.05 and h["delta"] > 0 and min(ps) > 0 else
                          "depth training hurts" if h["p_exact"] < 0.05 and h["delta"] < 0 and max(ps) < 0 else
                          "no detectable difference")
add("stabilizer_C3inj_vs_C3_s1", "C3inj", "C3", (1,))
add("DC3_vs_DC12_s1", "DC3", "DC12", (1,))
add("DC3_vs_C3_s1", "DC3", "C3", (1,))
add("continued_C3_vs_ALL3", "C3", "ALL3", (1, 2))
add("A2_ALL6_vs_ALL3", "ALL6", "ALL3", (1, 2))
res["notes"] = {"flops_per_token_vs_C3": {"DC12": round((2 + 2 * 12) / 8, 2), "DC3": round((2 + 2 * 3) / 8, 2),
                                          "ALL6_vs_ALL3": 1.75},
                "A2_break_even_pts": 3.3}
print(json.dumps(res, indent=1))
