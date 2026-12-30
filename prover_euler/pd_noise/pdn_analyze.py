"""Noise x injection 2x2 aggregates (director note 2026-12-30_noise_injection_2x2_euler.md + Science amendments
f2072043). Per cell and seed: NLL(3), best NLL and argmin r (with its FLOP multiple (2+2r)/8), G = NLL(3) - min over
r in {4..16}, D(8,12,16) = pd_depth "primary", rel_step at r = 16 (last pass), greedy agreement r3 vs 4/6/8.
Parity (wave 1): RLN / INJ seed 1 vs Pilot D (pilot_results.json numbers below) within 0.01 at r = 3; INJ D < 0.02.
Readout (both seeds): "helps depth" iff argmin r >= 4 and best(noise) < best(twin) - 0.002 in both seeds;
"shifts optimum, no net gain" iff G >= 0.005 but |best - best(twin)| <= 0.002; guard NLL(3) - NLL3(twin) <= 0.01.
Usage: pdn_analyze.py WORKDIR"""
import json, os, sys
W = sys.argv[1]
PILOT = {("rln", 1): 0.5923, ("rln", 2): 0.5882, ("inj", 1): 0.5911, ("inj", 2): 0.5904}
PILOT_D = {("inj", 1): 0.0046, ("inj", 2): 0.0044, ("rln", 1): 0.2295, ("rln", 2): 0.2380}
RS = ["1", "2", "3", "4", "6", "8", "12", "16"]
cells, out = {}, {"cells": {}, "parity": {}, "readout": {}}
for fam in ("rln", "inj"):
    for sg in ("0", "0.1", "0.3"):
        for sd in (1, 2):
            n = f"pdn_{fam}_n{sg}_s{sd}"; p = os.path.join(W, f"depth_{n}.json")
            if not os.path.exists(p):
                continue
            d = json.load(open(p)); nl = {r: d["nll_by_r"][r] for r in RS}
            best_r = min(RS, key=lambda r: nl[r]); g = nl["3"] - min(nl[r] for r in RS if int(r) >= 4)
            row = {"nll3": round(nl["3"], 5), "best": round(nl[best_r], 5), "argmin_r": int(best_r),
                   "argmin_flops_x": (2 + 2 * int(best_r)) / 8, "G": round(g, 5), "D_8_12_16": round(d["primary"], 5),
                   "nll_by_r": {r: round(v, 5) for r, v in nl.items()},
                   "rel_step_r16_last": round(d["diag_r16"]["rel_step"][-1], 5)}
            if "gamma_absmean" in d: row["gamma_absmean"] = round(d["gamma_absmean"], 5)
            gp = os.path.join(W, f"greedy_{n}.json")
            if os.path.exists(gp):
                gr = json.load(open(gp)); row["greedy_agree_r3"] = gr["agree_with_r3"]; row["greedy_em"] = gr["greedy_em"]
            cells[(fam, sg, sd)] = row; out["cells"][n] = row
for (fam, sd), ref in PILOT.items():
    c = cells.get((fam, "0", sd))
    if c:
        out["parity"][f"{fam}_s{sd}"] = {"euler_nll3": c["nll3"], "pilot_nll3": ref, "diff": round(c["nll3"] - ref, 5),
                                         "within_0.01": abs(c["nll3"] - ref) <= 0.01, "euler_D": c["D_8_12_16"],
                                         "pilot_D": PILOT_D[(fam, sd)], **({"inj_D_below_0.02": c["D_8_12_16"] < 0.02} if fam == "inj" else {})}
for fam in ("rln", "inj"):
    for sg in ("0.1", "0.3"):
        per = {}
        for sd in (1, 2):
            c, t = cells.get((fam, sg, sd)), cells.get((fam, "0", sd))
            if c and t:
                per[sd] = {"argmin_r": c["argmin_r"], "best_minus_twin": round(c["best"] - t["best"], 5), "G": c["G"],
                           "nll3_minus_twin": round(c["nll3"] - t["nll3"], 5)}
        lab = "incomplete"
        if len(per) == 2:
            helps = all(v["argmin_r"] >= 4 and v["best_minus_twin"] < -0.002 for v in per.values())
            shifts = all(v["G"] >= 0.005 and abs(v["best_minus_twin"]) <= 0.002 for v in per.values())
            lab = "helps depth" if helps else ("shifts optimum, no net gain" if shifts else "no depth gain")
        out["readout"][f"{fam}+N{sg}"] = {"per_seed": per, "label": lab,
                                         "guard_ok": all(v["nll3_minus_twin"] <= 0.01 for v in per.values()) if per else None}
print(json.dumps(out, indent=1))
