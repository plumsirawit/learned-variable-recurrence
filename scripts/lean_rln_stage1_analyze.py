#!/usr/bin/env python3
"""Frozen go rule for Lean stage 1 (reports/science_v2/lean_rln_stage1_prereg.md, incl. amendment 1)."""
import json
from pathlib import Path
REPO = Path(__file__).resolve().parent.parent
O = Path("/tmp/lvr-spongn/runs_m4/rln_diag")
C0 = json.loads((REPO / "reports/science_v2/r_depth_diagnostics.json").read_text())
out = {"seeds": {}, "C0_R": {}}
for s in (1, 2):
    d = json.loads((O / f"rln_s{s}.json").read_text())
    nll = {int(k): v for k, v in d["nll_by_r"].items()}
    step = {int(k): v["rel_step"] for k, v in d["dyn"].items()}
    out["seeds"][s] = {"nll_by_r": nll, "argmin_r": min(nll, key=nll.get), "train_logged_nll": d["train_logged_nll"],
                       "r6_minus_r3": nll[6] - nll[3], "r12_minus_r3": nll[12] - nll[3],
                       "rel_step_by_t": step, "rel_step_9to12": sum(step[t] for t in range(9, 13)) / 4,
                       "norm_pre_carried_ln": d.get("norm_pre_carried_ln"),
                       "rel_2step_by_t": {int(k): v["rel_2step"] for k, v in d["dyn"].items()}}
    c = C0[f"R_s{s}"]; cn = {int(k): v for k, v in c["nll_by_r"].items()}
    out["C0_R"][s] = {"nll_by_r": cn, "r6_minus_r3": cn[6] - cn[3],
                      "rel_step_9to12": sum(c["dyn"][str(t)]["rel_step"] for t in range(9, 13)) / 4}
S = out["seeds"]
g1 = {s: bool(S[s]["r6_minus_r3"] <= 0 or S[s]["argmin_r"] >= 6) for s in S}
g2 = {s: bool(S[s]["rel_step_9to12"] <= 0.04) for s in S}
m3 = (S[1]["nll_by_r"][3] + S[2]["nll_by_r"][3]) / 2
out["G3_mean_nll_r3"] = m3
out["decisions"] = {"G1_depth_helps_or_neutral": g1, "G2_converges": g2, "G3_no_in_dist_cost": bool(m3 <= 0.6078)}
out["go_stage2"] = bool(all(g1.values()) and all(g2.values()) and out["decisions"]["G3_no_in_dist_cost"])
(REPO / "reports/science_v2/lean_rln_stage1_results.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps({k: out[k] for k in ("decisions", "go_stage2", "G3_mean_nll_r3")}, indent=1))
for s in S:
    print(s, {r: round(v, 4) for r, v in S[s]["nll_by_r"].items()}, "argmin", S[s]["argmin_r"], "step9-12", round(S[s]["rel_step_9to12"], 4))
