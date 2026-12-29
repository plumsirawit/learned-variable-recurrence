#!/usr/bin/env python3
"""Programme S stage 2 analysis (stage2_addendum.md §4). Reads RUNS/<arch>_<sup>_sd<seed>/{result.json,
eval_items.jsonl} for arch in D8 D4 RLN E, sup in s0 s1 s1sh, seeds 1-3; writes aggregates to OUT (json).
Usage: ps2_analyze.py RUNS OUT [--boot 2000]"""
import json
import random
import statistics as st
import sys
from pathlib import Path

ARCHS, SUPS, SEEDS = ["D8", "D4", "RLN", "E"], ["s0", "s1", "s1sh"], [1, 2, 3]
UNSEEN = ["k2unseen", "k3", "k4", "k5", "k6"]
KX = [2, 3, 4, 5, 6]
CATS = ["k1", "k2seen"] + UNSEEN
T95_DF2 = 2.919986                       # one-sided 95% t quantile, df 2 -> two-sided 90% interval


def load(runs):
    R, items = {}, {}
    for a in ARCHS:
        for s in SUPS:
            for sd in SEEDS:
                d = Path(runs) / f"{a}_{s}_sd{sd}"
                R[a, s, sd] = json.loads((d / "result.json").read_text())
                it = {}
                for line in open(d / "eval_items.jsonl"):
                    r = json.loads(line)
                    it.setdefault(r["cat"], []).append(r["ok"])
                items[a, s, sd] = it
    return R, items


def endpoint(succ_by_cat):
    return 100 * st.mean(st.mean(succ_by_cat[c]) for c in UNSEEN)


def interaction(val, X, D, sd):
    """val(arch, sup, seed) -> points; I = (X s1 - X s0) - (D s1 - D s0)."""
    return (val(X, "s1", sd) - val(X, "s0", sd)) - (val(D, "s1", sd) - val(D, "s0", sd))


def slope(xs, ys):
    mx, my = st.mean(xs), st.mean(ys)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)


def analyse(R, items, nboot=2000, rng_seed=0):
    out = {"cells": {}, "contrasts": {}}
    ep = {k: endpoint({c: [float(v) for v in items[k][c]] for c in UNSEEN}) for k in R}
    for a in ARCHS:
        for s in SUPS:
            vals = [ep[a, s, sd] for sd in SEEDS]
            out["cells"][f"{a}_{s}"] = {
                "endpoint_seeds": vals, "endpoint_mean": st.mean(vals),
                "by_cat_mean": {c: 100 * st.mean(R[a, s, sd]["eval"][c]["success"] for sd in SEEDS) for c in CATS},
                "uses_subgoal_by_cat": {c: st.mean(R[a, s, sd]["eval"][c]["uses_subgoal"] for sd in SEEDS) for c in CATS},
                "mean_subgoals_by_cat": {c: st.mean(R[a, s, sd]["eval"][c]["mean_subgoals"] for sd in SEEDS) for c in CATS},
                "T_sweep": {sd: R[a, s, sd].get("T_sweep") for sd in SEEDS} if a in ("RLN", "E") else None}
    rng = random.Random(rng_seed)
    for X in ("RLN", "E"):
        for D in ("D8", "D4"):
            Is = [interaction(lambda a, s, sd: ep[a, s, sd], X, D, sd) for sd in SEEDS]
            m, sdv = st.mean(Is), st.stdev(Is)
            half = T95_DF2 * sdv / 3 ** 0.5
            byk = []
            for c in UNSEEN:
                byk.append(st.mean(interaction(lambda a, s, sd: 100 * R[a, s, sd]["eval"][c]["success"], X, D, sd)
                                   for sd in SEEDS))
            boots = []                                    # two-stage: seeds (shared index across cells), then items
            for _ in range(nboot):
                sds = [rng.choice(SEEDS) for _ in SEEDS]
                vals = []
                for sd in sds:
                    def val(a, s, sd=sd):
                        return 100 * st.mean(
                            st.mean(rng.choices(items[a, s, sd][c], k=len(items[a, s, sd][c]))) for c in UNSEEN)
                    vals.append(interaction(val, X, D, sd))
                boots.append(st.mean(vals))
            boots.sort()
            s1 = st.mean(ep[X, "s1", sd] for sd in SEEDS)
            s1sh = st.mean(ep[X, "s1sh", sd] for sd in SEEDS)
            lo, hi = m - half, m + half
            sl = slope(KX, byk)
            if (abs(m) <= 3 and lo <= 0 <= hi) or s1 <= s1sh:
                verdict = "NOT SUPPORTED"
            elif m >= 5 and lo > 0 and sl > 0:
                verdict = "SUPPORTED (in scope, synthetic)"
            else:
                verdict = "INCONCLUSIVE"
            out["contrasts"][f"{X}_vs_{D}"] = {
                "primary": D == "D8", "I_seeds": Is, "I_mean": m, "t90": [lo, hi],
                "boot90_descriptive": [boots[int(0.05 * nboot)], boots[int(0.95 * nboot) - 1]],
                "I_by_k_seedmean": dict(zip(UNSEEN, byk)), "slope_over_k": sl,
                "X_s1_endpoint": s1, "X_s1sh_endpoint": s1sh, "s1_gt_s1sh": s1 > s1sh, "verdict": verdict}
    return out


def synthetic_test():
    """Planted effects: RLN gets a +10 point s1 bonus growing with k; E none. Checks the verdict logic."""
    rng = random.Random(5)
    R, items = {}, {}
    base = {"k1": .95, "k2seen": .9, "k2unseen": .7, "k3": .5, "k4": .35, "k5": .25, "k6": .15}
    for a in ARCHS:
        for s in SUPS:
            for sd in SEEDS:
                ev, it = {}, {}
                for i, c in enumerate(CATS):
                    p = base[c] + (0.05 if s != "s0" else 0)
                    if a == "RLN" and s == "s1" and c in UNSEEN:
                        p += 0.04 * (UNSEEN.index(c) + 1)
                    p = min(1, max(0, p + rng.gauss(0, 0.01)))
                    oks = [rng.random() < p for _ in range(500)]
                    it[c] = oks
                    ev[c] = {"success": st.mean(oks), "uses_subgoal": 0.0, "mean_subgoals": 0.0}
                R[a, s, sd] = {"eval": ev, "T_sweep": {}}
                items[a, s, sd] = it
    out = analyse(R, items, nboot=200)
    c = out["contrasts"]
    assert c["RLN_vs_D8"]["verdict"].startswith("SUPPORTED"), c["RLN_vs_D8"]
    assert c["E_vs_D8"]["verdict"] == "NOT SUPPORTED", c["E_vs_D8"]
    assert c["RLN_vs_D8"]["slope_over_k"] > 0
    return {k: (round(v["I_mean"], 2), [round(x, 2) for x in v["t90"]], v["verdict"]) for k, v in c.items()}


if __name__ == "__main__":
    if sys.argv[1] == "--selftest":
        print(json.dumps(synthetic_test(), indent=1))
        sys.exit(0)
    nb = int(sys.argv[sys.argv.index("--boot") + 1]) if "--boot" in sys.argv else 2000
    R, items = load(sys.argv[1])
    res = analyse(R, items, nb)
    Path(sys.argv[2]).write_text(json.dumps(res, indent=1) + "\n")
    for k, v in res["contrasts"].items():
        print(k, round(v["I_mean"], 2), [round(x, 2) for x in v["t90"]], v["verdict"])
