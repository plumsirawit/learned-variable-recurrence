"""Programme S stage 1 analysis (prereg reports/science_v2/programme_s/prereg.md §2; addendum stage1_addendum.md).

Primary endpoint: verified solves as % of the 710-theorem panel, mean over 3 checkpoints x 2 sample seeds,
Delta = AO - max(S3, RST). The comparator is the better of S3 and RST by pooled mean; inside the bootstrap the max
is re-taken in every replicate (conservative).
Test: pooled exact McNemar (two-sided) on discordant (checkpoint, seed, theorem) pairs, AO vs the comparator;
two-stage bootstrap 90% CI (theorems, then checkpoints; seeds kept paired inside a checkpoint).
Verdict (fixed): Supported iff Delta >= +2 points and the 90% lower bound > 0. Not supported iff the 90% CI lies
within +-1.5 points, or AO's gain does not exceed AO-split's gain (gain over the same comparator). Else inconclusive.

usage: python scripts/ps1_analyze.py STAGE1_DIR OUT_JSON [--boot 10000] [--ckpts 1,2,3]
"""
import sys, json, glob, os, math, random, argparse, collections

ARMS = ["S3", "AO", "AOsplit", "RST"]
SEEDS = [11, 12]


def load(d, ck, arm, sd):
    R = {}
    for f in sorted(glob.glob(f"{d}/ck{ck}_{arm}_sd{sd}/results_*.jsonl")):
        for l in open(f):
            r = json.loads(l)
            R[(r["file"], r["decl_line"])] = r
    return R


def binom_two_sided(b, c):
    n, k = b + c, min(b, c)
    if n == 0:
        return 1.0
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("d"); ap.add_argument("out")
    ap.add_argument("--boot", type=int, default=10000); ap.add_argument("--ckpts", default="1,2,3")
    a = ap.parse_args()
    CK = [int(x) for x in a.ckpts.split(",")]
    data = {(ck, arm, sd): load(a.d, ck, arm, sd) for ck in CK for arm in ARMS for sd in SEEDS}
    keys = sorted(set.intersection(*[set(v) for v in data.values()]))
    for k, v in data.items():
        assert len(v) == 710, (k, len(v))
    assert len(keys) == 710
    T = len(keys)
    # V[arm][ck_idx][sd_idx][thm] in {0,1}
    V = {arm: [[[1 if data[(ck, arm, sd)][t].get("verified") else 0 for t in keys] for sd in SEEDS] for ck in CK]
         for arm in ARMS}

    def mean_pct(arm, tidx=None, cidx=None):
        tidx = range(T) if tidx is None else tidx
        cidx = range(len(CK)) if cidx is None else cidx
        tot = n = 0
        for c in cidx:
            for s in range(len(SEEDS)):
                row = V[arm][c][s]
                tot += sum(row[t] for t in tidx); n += len(tidx) if hasattr(tidx, "__len__") else T
        return 100.0 * tot / n

    m = {arm: mean_pct(arm) for arm in ARMS}
    comp = "S3" if m["S3"] >= m["RST"] else "RST"
    delta = m["AO"] - max(m["S3"], m["RST"])
    delta_split = m["AOsplit"] - max(m["S3"], m["RST"])
    # McNemar, pooled over (ck, seed, theorem)
    b = c = 0
    for ci in range(len(CK)):
        for si in range(len(SEEDS)):
            for t in range(T):
                x, y = V["AO"][ci][si][t], V[comp][ci][si][t]
                b += x and not y; c += y and not x
    p = binom_two_sided(b, c)
    # two-stage bootstrap: theorems, then checkpoints
    rng = random.Random(20261229)
    # precompute per (arm, ck) per-theorem counts over seeds
    cnt = {arm: [[sum(V[arm][ci][si][t] for si in range(len(SEEDS))) for t in range(T)] for ci in range(len(CK))]
           for arm in ARMS}
    boots, boots_split = [], []
    for _ in range(a.boot):
        ti = [rng.randrange(T) for _ in range(T)]
        cs = [rng.randrange(len(CK)) for _ in range(len(CK))]
        mm = {}
        for arm in ARMS:
            tot = 0
            for ci in cs:
                row = cnt[arm][ci]
                tot += sum(row[t] for t in ti)
            mm[arm] = 100.0 * tot / (T * len(cs) * len(SEEDS))
        boots.append(mm["AO"] - max(mm["S3"], mm["RST"]))
        boots_split.append(mm["AOsplit"] - max(mm["S3"], mm["RST"]))
    boots.sort(); boots_split.sort()
    q = lambda xs, f: xs[min(len(xs) - 1, max(0, int(round(f * (len(xs) - 1)))))]
    lo, hi = q(boots, 0.05), q(boots, 0.95)
    supported = delta >= 2.0 and lo > 0
    not_sup_null = lo >= -1.5 and hi <= 1.5
    not_sup_split = delta <= delta_split
    verdict = "supported" if supported and not not_sup_split else (
        "not supported" if (not_sup_null or not_sup_split) else "inconclusive")
    # mechanism counts (AO arm), descriptive
    mech = collections.Counter(); per_run = []
    for ck in CK:
        for sd in SEEDS:
            R = data[(ck, "AO", sd)]; S = data[(ck, "S3", sd)]
            ver = [t for t in keys if R[t].get("verified")]
            st = lambda t, k: (R[t].get("stats") or {}).get(k, 0)
            mech["ao_verified"] += len(ver)
            mech["ao_verified_using_lemma"] += sum(1 for t in ver if st(t, "lemma_used") > 0)
            for k in ("lemma_props", "lemma_true", "lemma_used", "cache_hits", "and_nodes", "nonlocal_flat",
                      "assembly_fail", "exp", "exp_with_lemma"):
                mech[k] += sum(st(t, k) for t in keys)
            mech["gained_vs_S3"] += sum(1 for t in keys if R[t].get("verified") and not S[t].get("verified"))
            mech["displaced_vs_S3"] += sum(1 for t in keys if S[t].get("verified") and not R[t].get("verified"))
            mech["searches"] += T
    mech_out = dict(mech)
    mech_out["share_ao_proofs_using_lemma"] = mech["ao_verified_using_lemma"] / max(1, mech["ao_verified"])
    mech_out["proposals_per_theorem"] = mech["lemma_props"] / mech["searches"]
    mech_out["proposals_true_unused"] = mech["lemma_true"] - mech["lemma_used"]
    mech_out["cache_hits_per_search"] = mech["cache_hits"] / mech["searches"]
    per_cell = {f"ck{ck}_{arm}_sd{sd}": sum(1 for t in keys if data[(ck, arm, sd)][t].get("verified"))
                for ck in CK for arm in ARMS for sd in SEEDS}
    out = {"panel": T, "checkpoints": CK, "seeds": SEEDS, "mean_verified_pct": m, "comparator": comp,
           "delta_pts": delta, "delta_split_pts": delta_split, "ci90": [lo, hi],
           "ci90_split": [q(boots_split, 0.05), q(boots_split, 0.95)],
           "mcnemar": {"ao_only": b, "comp_only": c, "p_two_sided": p}, "verdict": verdict,
           "verdict_parts": {"delta_ge_2": delta >= 2.0, "lo_gt_0": lo > 0, "ci_within_1.5": not_sup_null,
                             "ao_gain_le_split_gain": not_sup_split},
           "mechanism": mech_out, "verified_per_run": per_cell, "boot": a.boot}
    json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("mean_verified_pct", "comparator", "delta_pts", "ci90", "mcnemar", "verdict")}))


if __name__ == "__main__":
    main()
