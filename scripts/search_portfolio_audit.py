#!/usr/bin/env python3
"""Retrospective search-portfolio audit (director request 22 Dec 2026,
reports/handoff/notes_from_director/2026-12-22_search_portfolio.md). CPU only, saved dev outcomes only.

Question: with two S3 attempts per theorem, does a different model as the second attempt (R-LN) cover more new
verified proofs than repeating D8 (same checkpoint, other repeat) or using the other D8 seed?

Design (fixed before inspecting pairwise overlaps):
  anchors   = the 4 D8 runs (seed s1/s2 x repeat a/b); first attempt
  options   = same_ckpt  : the other repeat of the same D8 checkpoint            (1 eligible run per anchor)
              other_seed : both repeats of the other D8 seed                     (2 eligible runs)
              mixed_RLN  : all 4 R-LN runs (seeds 1, 2 x repeats a, b)            (4 eligible runs)
  per pair  : coverage |A u B|, overlap |A n B|, added |A u B| - |A|; a theorem counts once per pair
  aggregate : uniform mean over eligible second runs within an option, then equal weight over anchors
  primary   : mixed_RLN added - max(mean same_ckpt added, mean other_seed added)  (stronger control chosen on the
              anchor-averaged means, as specified)
  secondary : the same at the first 16 expansions per attempt (solved with exp <= 16)
  cost      : summed wall clock (s) and Lean calls (stats.run) per pair, from the saved records
  bootstrap : 2000 paired resamples of theorem IDs (all runs of a theorem move together), conditional on checkpoints
  rule      : recommend an independent confirmation only if primary >= +3, positive for both anchor seeds and cost
              comparable (mixed pair cost within 10% of the control pair cost on clock and on Lean calls)
Outputs aggregate numbers only (no theorem identifiers or paths) to reports/science_v2/search_portfolio_audit.json.
"""
import glob, json, os
from pathlib import Path
import numpy as np

REPO = Path(__file__).resolve().parent.parent
P2 = Path(os.environ.get("LVR_P2", "/tmp/lvr-spongn/runs_p2"))
sel = json.loads((REPO / "reports/science_v2/c0_lr_selection.json").read_text())
RUNS = {}
for s in ("s1", "s2"):
    for rep, tag in (("a", "sv2c0_s3a"), ("b", "sv2c0_s3b")):
        RUNS[f"D8_{s}{rep}"] = P2 / f"dev_{tag}" / f"auto_{sel['D8'][s]}"
    for rep, tag in (("a", "rln_s3a"), ("b", "rln_s3b")):
        RUNS[f"RLN_{s}{rep}"] = P2 / f"dev_{tag}" / f"auto_rln_s1_R_ln_lr0.001_{s}"
PUBLISHED = {"D8_s1a": 130, "D8_s1b": 133, "D8_s2a": 145, "D8_s2b": 127,          # c0 / rln_search reports
             "RLN_s1a": 132, "RLN_s1b": 130, "RLN_s2a": 137, "RLN_s2b": 132}

out = {"reconciliation": {}}
recs = {}
for k, d in RUNS.items():
    if not (d / "DONE").exists() or (d / "FAILED").exists():
        out["reconciliation"][k] = "incomplete"; continue
    rows = {}
    for f in glob.glob(str(d / "results_*.jsonl")):
        for r in map(json.loads, open(f)):
            rows[(r["file"], r["decl"])] = r
    recs[k] = rows
if len(recs) < len(RUNS):
    out["verdict"] = "stopped: incomplete runs"; print(json.dumps(out, indent=1)); raise SystemExit(1)
ids = sorted(next(iter(recs.values())))
same_ids = all(sorted(v) == ids for v in recs.values())
ok = lambda r: bool(r.get("verified", r["solved"]))
tot = {k: sum(ok(r) for r in v.values()) for k, v in recs.items()}
out["reconciliation"] = {"n_theorems": len(ids), "identical_id_sets": same_ids, "totals": tot,
                         "totals_match_published": all(tot[k] == PUBLISHED[k] for k in tot),
                         "settings": "all 8 runs: scripts/p2_dev.sh, NSH=32, STATES=prefix, GUARD=true, reexpand 2.0, k=8, max_exp 32, max_s 120"}
if not same_ids or not out["reconciliation"]["totals_match_published"]:
    out["verdict"] = "stopped: reconciliation failed"; print(json.dumps(out, indent=1)); raise SystemExit(1)

keys = list(RUNS)
S = np.array([[ok(recs[k][i]) for i in ids] for k in keys], bool)                        # solved, full 120 s
S16 = np.array([[ok(recs[k][i]) and recs[k][i]["exp"] <= 16 for i in ids] for k in keys], bool)
CLK = np.array([[recs[k][i]["s"] for i in ids] for k in keys], float)
LEAN = np.array([[recs[k][i]["stats"].get("run", 0) for i in ids] for k in keys], float)
ix = {k: j for j, k in enumerate(keys)}
anchors = ["D8_s1a", "D8_s1b", "D8_s2a", "D8_s2b"]


def options(a):
    s, rep = a[3:5], a[5]
    other = "s2" if s == "s1" else "s1"
    return {"same_ckpt": [f"D8_{s}{'b' if rep == 'a' else 'a'}"],
            "other_seed": [f"D8_{other}a", f"D8_{other}b"],
            "mixed_RLN": ["RLN_s1a", "RLN_s1b", "RLN_s2a", "RLN_s2b"]}


def table(M, w=None):
    """Per anchor and option: mean coverage, overlap, added over eligible second runs. w: theorem weights."""
    w = np.ones(M.shape[1]) if w is None else w
    res = {}
    for a in anchors:
        A = M[ix[a]]; res[a] = {}
        for o, runs in options(a).items():
            cov = [float(((A | M[ix[b]]) * w).sum()) for b in runs]
            ovl = [float(((A & M[ix[b]]) * w).sum()) for b in runs]
            res[a][o] = {"first": float((A * w).sum()), "coverage": np.mean(cov), "overlap": np.mean(ovl),
                         "added": np.mean(cov) - float((A * w).sum())}
    return res


def summarize(res):
    opt = ("same_ckpt", "other_seed", "mixed_RLN")
    mean = {o: float(np.mean([res[a][o]["added"] for a in anchors])) for o in opt}
    strongest = max(("same_ckpt", "other_seed"), key=lambda o: mean[o])
    by_seed = {s: {o: float(np.mean([res[a][o]["added"] for a in anchors if a[3:5] == s])) for o in opt} for s in ("s1", "s2")}
    adv_seed = {s: by_seed[s]["mixed_RLN"] - by_seed[s][strongest] for s in by_seed}
    return {"mean_added": mean, "stronger_control": strongest, "primary_mixed_minus_stronger": mean["mixed_RLN"] - mean[strongest],
            "by_anchor_seed_added": by_seed, "advantage_by_anchor_seed": adv_seed,
            "mean_coverage": {o: float(np.mean([res[a][o]["coverage"] for a in anchors])) for o in opt},
            "mean_overlap": {o: float(np.mean([res[a][o]["overlap"] for a in anchors])) for o in opt}}


def boot(M, strongest, n=2000, seed=0):
    rng = np.random.default_rng(seed); N = M.shape[1]; v = []
    for _ in range(n):
        w = np.bincount(rng.integers(0, N, N), minlength=N).astype(float)
        r = table(M, w); m = {o: np.mean([r[a][o]["added"] for a in anchors]) for o in ("same_ckpt", "other_seed", "mixed_RLN")}
        v.append(m["mixed_RLN"] - m[strongest])                     # stronger control fixed from the point estimate
    return {"ci90": [float(np.quantile(v, .05)), float(np.quantile(v, .95))], "p_le_0": float(np.mean(np.array(v) <= 0))}


def cost():
    c = {}
    for o in ("same_ckpt", "other_seed", "mixed_RLN"):
        clk, ln = [], []
        for a in anchors:
            clk.append(np.mean([CLK[ix[a]].sum() + CLK[ix[b]].sum() for b in options(a)[o]]))
            ln.append(np.mean([LEAN[ix[a]].sum() + LEAN[ix[b]].sum() for b in options(a)[o]]))
        c[o] = {"pair_clock_h": float(np.mean(clk)) / 3600, "pair_lean_calls": float(np.mean(ln))}
    c["per_run_mean_s_per_theorem"] = {k: float(CLK[ix[k]].mean()) for k in keys}
    c["per_run_mean_lean_calls_per_theorem"] = {k: float(LEAN[ix[k]].mean()) for k in keys}
    return c


full = table(S); s_full = summarize(full)
s16 = summarize(table(S16))
out["per_anchor_full"] = full
out["full_120s"] = s_full; out["full_120s"]["bootstrap"] = boot(S, s_full["stronger_control"])
out["first16_expansions"] = s16; out["first16_expansions"]["bootstrap"] = boot(S16, s16["stronger_control"])
out["cost"] = cost()
ctrl = out["cost"][s_full["stronger_control"]]; mix = out["cost"]["mixed_RLN"]
comparable = abs(mix["pair_clock_h"] / ctrl["pair_clock_h"] - 1) <= 0.10 and abs(mix["pair_lean_calls"] / ctrl["pair_lean_calls"] - 1) <= 0.10
out["decision"] = {"primary_ge_3": bool(s_full["primary_mixed_minus_stronger"] >= 3),
                   "positive_both_anchor_seeds": bool(min(s_full["advantage_by_anchor_seed"].values()) > 0),
                   "cost_comparable_within_10pct": bool(comparable)}
out["decision"]["recommend_independent_confirmation"] = bool(all(out["decision"].values()))
(REPO / "reports/science_v2/search_portfolio_audit.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
print(json.dumps({k: out[k] for k in ("reconciliation", "full_120s", "first16_expansions", "decision")}, indent=1, default=float))
print("pair cost", {o: out["cost"][o] for o in ("same_ckpt", "other_seed", "mixed_RLN")})
