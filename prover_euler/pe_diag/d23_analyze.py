"""C1 diagnosis D2 / D3 analysis (Science spec 89d713a7): paired contrasts, cluster bootstrap (2,000 resamples,
seed 20261229, 90 % percentile interval), per parent and pooled over the 4 parents with equal weight, and the
spec's reading tables. Aggregates only on stdout (safe for git).
Usage: d23_analyze.py SETDIR SCOREDIR [PARSE_RESULTS.json]"""
import json, os, sys
import numpy as np
setdir, sd = sys.argv[1:3]; parse_p = sys.argv[3] if len(sys.argv) > 3 else None
P = ["d842m_s1_run", "d842m_s2_run", "rln21m_s1_run2", "rln21m_s2_run"]
CON = [("r2_control", "parent"), ("r1_control", "parent"), ("r1_student", "parent"), ("r2_student", "parent"),
       ("r2_student", "r2_control")]
R = 2000; rng = np.random.default_rng(20261229)
def ci(x): return [round(float(np.percentile(x, 5)), 5), round(float(np.percentile(x, 95)), 5)]
out = {"D2": {}, "D3": {}}
# ---------------- D2 ----------------
for setn in ("d2_slice", "d2_ref"):
    cl = [json.loads(l)["cl"] for l in open(os.path.join(setdir, setn + ".jsonl"), encoding="utf-8")]
    u, inv = np.unique(cl, return_inverse=True); G = len(u)
    W = rng.multinomial(G, np.full(G, 1 / G), size=R)            # cluster resample weights (R, G)
    def agg(label):
        z = np.load(os.path.join(sd, f"{setn}__{label}.npz")); s, n = z["s"], z["n"]
        Sg = np.bincount(inv, s, G); Ng = np.bincount(inv, n, G)
        return s.sum() / n.sum(), (W @ Sg) / (W @ Ng)
    res = {"pairs": len(cl), "clusters": int(G)}
    for a, b in CON:
        per, boots = {}, []
        for p in P:
            va, ba = agg(f"{a}__{p}"); vb, bb = agg(f"{b}__{p}")
            per[p] = {"delta": round(float(va - vb), 5), "ci90": ci(ba - bb), "a": round(float(va), 5), "b": round(float(vb), 5)}
            boots.append(ba - bb)
        pooled = np.mean([per[p]["delta"] for p in P]); pb = np.mean(boots, 0)
        res[f"{a}-{b}"] = {"pooled": round(float(pooled), 5), "pooled_ci90": ci(pb),
                           "n_pos": sum(per[p]["delta"] > 0 for p in P), "per_parent": per}
    out["D2"][setn] = res
pm = out["D2"]["d2_slice"]["r2_control-parent"]; rf = out["D2"]["d2_ref"]["r2_control-parent"]
lo, hi = pm["pooled_ci90"]
rises = pm["pooled"] > 0 and lo > 0 and pm["n_pos"] >= 3
if rises and rf["pooled"] < 0 and rf["pooled_ci90"][1] < 0: reading = "memorization signature"
elif rises: reading = "rises"
elif lo >= -0.01 and hi <= 0.01: reading = "flat"
elif pm["pooled"] < 0 and hi < 0: reading = "falls"
else: reading = "otherwise (inconclusive)"
out["D2"]["reading"] = reading
# ---------------- D3 ----------------
parse = json.load(open(parse_p)) if parse_p else None
for setn in ("d3_train", "d3_post"):
    res = {}
    def load(label):
        rows = [json.loads(l) for l in open(os.path.join(sd, f"{setn}__{label}.jsonl"), encoding="utf-8")]
        m = {"h0": np.array([r["h0"] for r in rows]), "er": np.array([r["er"] for r in rows]),
             "distinct": np.array([r["distinct"] for r in rows])}
        if parse is not None:
            m["parse"] = np.array(parse[f"{setn}__{label}"])
        return m
    S = None
    for a, b in CON[:4]:
        per = {}
        for p in P:
            A, B = load(f"{a}__{p}"), load(f"{b}__{p}"); S = len(A["er"])
            idx = rng.integers(0, S, size=(R, S)); d = {}
            for k in A:
                diff = A[k] - B[k]
                d[k] = {"delta": round(float(diff.mean()), 5), "ci90": ci(diff[idx].mean(1)),
                        "a": round(float(A[k].mean()), 5), "b": round(float(B[k].mean()), 5)}
            per[p] = d
        res[f"{a}-{b}"] = per
    c = res["r2_control-parent"]
    sharper = sum(c[p]["er"]["delta"] < 0 and c[p]["er"]["ci90"][1] < 0 and
                  c[p]["distinct"]["delta"] < 0 and c[p]["distinct"]["ci90"][1] < 0 for p in P)
    reads = {"sharper_parents": sharper, "sharper": sharper >= 3}
    if parse is not None:
        reads["parse_drop_parents"] = sum(c[p]["parse"]["delta"] <= -0.02 and c[p]["parse"]["ci90"][1] < 0 for p in P)
    res["states"] = S; res["reading"] = reads
    out["D3"][setn] = res
print(json.dumps(out, indent=1))
