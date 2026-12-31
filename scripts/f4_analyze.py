#!/usr/bin/env python3
"""F4 (V64 value pilot) panel analysis, F4_v64_value_pilot_spec.md §5-§6.
Written 31 Dec 2026 ~15:40 CET by Science (Fred, swart) while the panel search was running (about 25% done). The
author had seen only running partial verified totals per cell from the progress check, no pairing or contrast.
Statistics copied from lp_pilot2_analyze.py (same pairing, 710-key coverage assertion incl. the 23 prefix
fallbacks, exact McNemar, conditional Clopper-Pearson CI, file cluster bootstrap).

Arms (panel, 2 seeds): c_s{s} = C policy-only fine-tune; v0_s{s} = V64 fine-tune, beta 0; vb_s{s} = V64, beta* = 1.0.
Primary (spec §6): Vb vs C pooled over 1,420 pairs. KEEP V64 iff delta >= +22 (+1.5 pts), exact p < 0.05 and
delta > 0 in both seeds; otherwise DROP. Secondary (descriptive): V0 vs C (multitask effect), Vb vs V0 (search-time
value effect), node-count efficiency (verified by expansion 40/80/160 - here anytime at <= 4/8/16/32 and 40/80/160),
and C vs its parent ATOM-4p (Pilot 1 lp1_atom4p_s{s}; descriptive fine-tune effect). Output: aggregates only (JSON).
"""
import json, random, sys, glob, os
from math import comb
from pathlib import Path

L = Path(os.environ.get("F4_PANEL", "/tmp/lvr-spongn/learnpilots/f4/panel")); LP = Path("/tmp/lvr-spongn/learnpilots/search"); P = Path("/home/c/spongn/lvr_share/pilot1")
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



RUNS = {"C": "c_s{}", "V0": "v0_s{}", "Vb": "vb_s{}"}
R = {a: {s: load(t.format(s)) for s in (1, 2)} for a, t in RUNS.items()}
R["P"] = {s: load(f"lp1_atom4p_s{s}", LP) for s in (1, 2)}
keys = sorted(PANEL); keys_pref = sorted(PANEL - FALLB)
res = {"written_before_contrasts": "2026-12-31 ~15:40 CET", "panel": len(keys), "runs": {}, "incomplete_or_not_run": []}
names = dict(RUNS, P="lp1_atom4p_s{}")
for a, t in names.items():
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
            "anytime_verified": {B: sum(ver(x, B) for x in rows.values()) for B in (4, 8, 16, 32, 40, 80, 160)},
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


add("primary_Vb_vs_C", "Vb", "C", (1, 2))
if isinstance(res["primary_Vb_vs_C"], dict):
    h = res["primary_Vb_vs_C"]; ps = [h["per_seed"][s]["delta_pts"] for s in (1, 2)]
    res["primary_verdict"] = "KEEP V64" if (h["delta"] >= 22 and h["p_exact"] < 0.05 and min(ps) > 0) else "DROP V64"
add("V0_vs_C", "V0", "C", (1, 2))
add("Vb_vs_V0", "Vb", "V0", (1, 2))
add("C_vs_parent_ATOM4p", "C", "P", (1, 2))
print(json.dumps(res, indent=1))
