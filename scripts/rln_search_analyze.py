#!/usr/bin/env python3
"""Frozen analysis for the R-LN search check (reports/science_v2/rln_search_prereg.md). Dev only."""
import glob, json
from pathlib import Path
import numpy as np
REPO = Path(__file__).resolve().parent.parent; P2 = Path("/tmp/lvr-spongn/runs_p2")
sel = json.loads((REPO / "reports/science_v2/c0_lr_selection.json").read_text())
def load(tag, ck):
    d = P2 / f"dev_{tag}" / f"auto_{ck}"
    if not (d / "DONE").exists(): return None
    return {(r["file"], r["decl"]): r for f in glob.glob(f"{d}/results_*.jsonl") for r in map(json.loads, open(f))}
ok = lambda r: bool(r.get("verified", r["solved"]))
def summ(rows):
    v = list(rows.values())
    return {"n": len(v), "solved": sum(ok(x) for x in v),
            "by_expansions": {k: sum(ok(x) and x["exp"] <= k for x in v) for k in (4, 8, 16, 24)},
            "mean_expansions": float(np.mean([x["exp"] for x in v])), "clock_cut_frac": float(np.mean([x["s"] >= 119 for x in v])),
            "mean_s": float(np.mean([x["s"] for x in v]))}
arms = {"RLN": {s: f"rln_s1_R_ln_lr0.001_s{s[-1]}" for s in ("s1", "s2")}, "R": sel["R"], "D8": sel["D8"], "D4": sel["D4"]}
tags = {"RLN": ("rln_s3a", "rln_s3b"), "R": ("sv2c0_s3a", "sv2c0_s3b"), "D8": ("sv2c0_s3a", "sv2c0_s3b"), "D4": ("sv2c0_s3a", "sv2c0_s3b")}
out = {"runs": {}, "missing": []}
for a in arms:
    for s in ("s1", "s2"):
        for t in tags[a]:
            rows = load(t, arms[a][s])
            if rows is None: out["missing"].append(f"{a}_{s}_{t}"); continue
            out["runs"][f"{a}_{s}_{t}"] = summ(rows)
def seedmean(a, s, key=lambda r: r["solved"]):
    v = [key(out["runs"][f"{a}_{s}_{t}"]) for t in tags[a] if f"{a}_{s}_{t}" in out["runs"]]
    return float(np.mean(v)) if v else None
fam = lambda a, key=lambda r: r["solved"]: float(np.mean([seedmean(a, s, key) for s in ("s1", "s2")]))
if not [m for m in out["missing"] if m.startswith("RLN")]:
    out["S3_all"] = {a: fam(a) for a in arms}
    out["per_seed"] = {a: {s: seedmean(a, s) for s in ("s1", "s2")} for a in arms}
    d = {s: out["per_seed"]["RLN"][s] - out["per_seed"]["R"][s] for s in ("s1", "s2")}
    out["Q1_RLN_minus_R"] = {"mean": float(np.mean(list(d.values()))), "per_seed": d}
    out["Q2_RLN_minus_D8"] = out["S3_all"]["RLN"] - out["S3_all"]["D8"]
    out["matched16"] = {a: fam(a, lambda r: r["by_expansions"][16]) for a in arms}
    out["matched24"] = {a: fam(a, lambda r: r["by_expansions"][24]) for a in arms}
    out["run_to_run_abs_diff_C0"] = {a: [abs(out["runs"][f"{a}_{s}_sv2c0_s3a"]["solved"] - out["runs"][f"{a}_{s}_sv2c0_s3b"]["solved"]) for s in ("s1", "s2")] for a in ("R", "D8", "D4")}
    out["decisions"] = {"Q1_transfers": bool(out["Q1_RLN_minus_R"]["mean"] >= 3 and min(d.values()) >= 0),
                        "Q2_within_3_of_D8": bool(out["Q2_RLN_minus_D8"] >= -3), "Q2_beats_D8_by_3": bool(out["Q2_RLN_minus_D8"] >= 3)}
(REPO / "reports/science_v2/rln_search_results.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps({k: out.get(k) for k in ("missing", "S3_all", "per_seed", "Q1_RLN_minus_R", "Q2_RLN_minus_D8", "matched16", "matched24", "run_to_run_abs_diff_C0", "decisions")}, indent=1))
