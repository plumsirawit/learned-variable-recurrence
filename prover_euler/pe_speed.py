"""Search wall-time decomposition from existing pool results (aggregates only).
Per search: wall_s ~ a + b*expansions + c*candidates_tried + d*timeouts + e*closed(verification run), least squares.
Usage: pe_speed.py RESULTS_ROOT"""
import json, glob, sys, numpy as np
root = sys.argv[1]
for name, pats in (("L1m (B=16)", ["c1b_r1_*_L1m"]), ("C1 pool (B=8)", ["c1_r1_*", "c1_r2_*"])):
    R = [json.loads(l) for p in pats for f in glob.glob(f"{root}/{p}/shard*.jsonl") for l in open(f)]
    w = np.array([r["wall_s"] for r in R]); e = np.array([r["expansions"] for r in R], float)
    c = np.array([r["candidates_tried"] for r in R], float); to = np.array([r["timeouts"] for r in R], float)
    v = np.array([r.get("solved_at") is not None for r in R], float); rs = np.array([r.get("restarts", 0) for r in R], float)
    X = np.c_[np.ones(len(R)), e, c, to, v]
    beta = np.linalg.lstsq(X, w, rcond=None)[0]; pred = X @ beta
    r2 = 1 - ((w - pred) ** 2).sum() / ((w - w.mean()) ** 2).sum()
    parts = (X * beta).sum(0) / w.sum()
    print(json.dumps({"set": name, "n": len(R), "wall_mean": round(w.mean(), 1), "wall_median": round(float(np.median(w)), 1),
                      "wall_p90": round(float(np.percentile(w, 90)), 1), "expansions_mean": round(e.mean(), 2),
                      "candidates_mean": round(c.mean(), 1), "timeouts_per_search": round(to.mean(), 3),
                      "share_searches_with_timeout": round(float((to > 0).mean()), 3), "restarts_mean": round(rs.mean(), 3),
                      "closed_share": round(v.mean(), 3),
                      "coef_s": dict(zip(["intercept", "per_expansion", "per_candidate", "per_timeout", "per_close"], beta.round(2).tolist())),
                      "r2": round(float(r2), 3),
                      "share_of_wall": dict(zip(["intercept", "expansions", "candidates", "timeouts", "closes"], parts.round(3).tolist())),
                      "timeouts_at_10s_share": round(float(10 * to.sum() / w.sum()), 3)}))
