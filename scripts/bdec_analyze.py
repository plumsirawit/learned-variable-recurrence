#!/usr/bin/env python3
"""Analysis for the batched-decoding study (frozen design: reports/science_v2/batched_decode_validation.md).
P1 uses the exact b2-kvparity definitions of 24 Dec: solved = verified and exp <= 32; greedy root = root_cands[0]."""
import json, glob, os, sys

O = "/tmp/lvr-spongn/bdec"; REF = "/tmp/lvr-spongn/runs_b2/kvpar"


def load(d):
    r = {}
    for f in glob.glob(d + "/results_*.jsonl"):
        for l in open(f):
            x = json.loads(l); r[(x["file"], x["decl_line"])] = x
    return r


solved = lambda x: bool(x.get("verified")) and x.get("exp", 99) <= 32
g0 = lambda x: (x.get("root_cands") or [None])[0]
out = {}

if os.path.exists(f"{O}/PARITY_DONE"):
    R = {("ref", sd): load(f"{REF}/kvfalse_sd{sd}") for sd in (51, 52)}
    R.update({("bat", sd): load(f"{O}/p1_b16_sd{sd}") for sd in (51, 52)})
    keys = set.intersection(*[set(v) for v in R.values()])
    sol = {k: sum(solved(v[t]) for t in keys) for k, v in R.items()}
    d = sum(sol[("bat", sd)] - sol[("ref", sd)] for sd in (51, 52)) / 2
    same = sum(g0(R[("ref", sd)][t]) == g0(R[("bat", sd)][t]) for sd in (51, 52) for t in keys); n = 2 * len(keys)
    sec = {a: round(sum(R[(a, sd)][t]["s"] for sd in (51, 52) for t in keys) / n, 1) for a in ("ref", "bat")}
    out["P1"] = {"n_theorems": len(keys), "solves": {f"{a}_sd{sd}": sol[(a, sd)] for a, sd in sol},
                 "mean_delta": d, "greedy_same": same, "of": n, "greedy_rate": round(same / n, 3),
                 "mean_search_s": sec, "pass": abs(d) <= 4 and same / n >= 0.90}
    A, B = load(f"{O}/p2_b1_sd51"), R[("bat", 51)]
    k2 = sorted(set(A) & set(B)); diff = []
    for t in k2:
        a, b = A[t], B[t]
        fields = [f for f in ("solved", "proof", "exp", "root_cands", "verified") if a.get(f) != b.get(f)]
        if fields:
            diff.append({"thm": f"{t[0]}:{t[1]}", "fields": fields, "lean_s": (a["stats"].get("lean_s"), b["stats"].get("lean_s")),
                         "restarts": (a["stats"].get("restarts"), b["stats"].get("restarts"))})
    out["P2"] = {"n_theorems": len(k2), "identical": len(k2) - len(diff), "mismatches": diff}

th = {}
for D in sorted(glob.glob(f"{O}/thru_*_N*")):
    try:
        n = int(open(f"{D}/n_done").read()); t = int(open(f"{D}/t_stop").read()) - int(open(f"{D}/t_start").read())
    except FileNotFoundError:
        continue
    arm, N = D.split("_")[-2], int(D.split("N")[-1])
    th.setdefault(N, {})[arm] = {"searches": n, "wall_s": t, "per_card_hour": round(n * 3600 / t, 1),
                                 "gpu_at_stop": open(f"{D}/gpu_at_stop").read().strip()}
for N, v in th.items():
    for a in ("bat", "batg"):
        if "ref" in v and a in v and v["ref"]["searches"]:
            v[f"ratio_{a}_over_ref"] = round(v[a]["per_card_hour"] / v["ref"]["per_card_hour"], 2)
# graphs parity: batg vs bat, same theorems and seeds, identical trees expected
gp = {}
for N in (1, 4, 16):
    A, B = load(f"{O}/thru_bat_N{N}"), load(f"{O}/thru_batg_N{N}")
    ks = set(A) & set(B)
    if ks:
        gp[N] = {"common": len(ks), "identical": sum(all(A[t].get(f) == B[t].get(f) for f in ("solved", "proof", "exp", "root_cands")) for t in ks)}
out["graphs_parity"] = gp
out["throughput"] = th
out["bench"] = {g: [json.loads(l) for l in open(f"{O}/bench_{g}.jsonl")] for g in ("nographs", "graphs")
                if os.path.exists(f"{O}/bench_{g}.jsonl")}
print(json.dumps(out, indent=1))
