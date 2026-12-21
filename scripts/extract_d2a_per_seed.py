#!/usr/bin/env python3
"""Extract per-seed v2-D2a results for P-L6 vs P-S14 from the original run records (no new computation on models).
Reads /tmp/lvr-spongn/runs_v2d/d2a_P-{L6,S14}_s{17,18,19}/result.json; writes reports/v2D/d2a_per_seed.csv and
prints the tables used in reports/v2D/d2a_per_seed.md."""
import csv, hashlib, json, statistics as st
from pathlib import Path

RUNS = Path("/tmp/lvr-spongn/runs_v2d"); OUT = Path(__file__).resolve().parent.parent / "reports/v2D"
ARMS, SEEDS, DS = ("P-L6", "P-S14"), (17, 18, 19), (6, 8, 10, 12, 16)
R = {(a, s): json.loads((RUNS / f"d2a_{a}_s{s}/result.json").read_text()) for a in ARMS for s in SEEDS}
sha = {f"d2a_{a}_s{s}/result.json": hashlib.sha256((RUNS / f"d2a_{a}_s{s}/result.json").read_bytes()).hexdigest() for a in ARMS for s in SEEDS}
v = lambda a, s, d, met: R[(a, s)]["test"][f"test_n12d{d}_{met}"] * 100
rows = []
for a in ARMS:
    for s in SEEDS:
        for d in DS:
            rows.append({"arm": a, "seed": s, "n": 12, "d": d, "opt_pct": round(v(a, s, d, "opt"), 1),
                         "solve_pct": round(v(a, s, d, "solve"), 1), "act_pct": round(v(a, s, d, "act"), 1),
                         "n_items": R[(a, s)]["spec"]["n_test"]})
with open(OUT / "d2a_per_seed.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for met in ("opt", "solve"):
    print(f"\n## {met}")
    print("| arm | seed | " + " | ".join(f"d{d}" for d in DS) + " | mean d12, d16 |")
    print("|---|---|" + "---|" * (len(DS) + 1))
    for a in ARMS:
        for s in SEEDS:
            print(f"| {a} | {s} | " + " | ".join(f"{v(a, s, d, met):.1f}" for d in DS) + f" | {(v(a, s, 12, met) + v(a, s, 16, met)) / 2:.1f} |")
    print("\nseed means (reproduction check):", {a: {d: round(st.mean(v(a, s, d, met) for s in SEEDS), 2) for d in DS} for a in ARMS})
    m = {a: [(v(a, s, 12, met) + v(a, s, 16, met)) / 2 for s in SEEDS] for a in ARMS}
    diff = [x - y for x, y in zip(m["P-L6"], m["P-S14"])]
    print("per-seed mean(d12, d16):", {a: [round(x, 1) for x in m[a]] for a in ARMS})
    print("arm means:", {a: round(st.mean(m[a]), 2) for a in ARMS}, "sample SD:", {a: round(st.stdev(m[a]), 2) for a in ARMS})
    print("paired L6 - S14 by seed:", [round(x, 1) for x in diff], "mean", round(st.mean(diff), 2), "sample SD", round(st.stdev(diff), 2))
print("\nparams/block apps/steps/train_s:", {k: (r["n_params"], r["block_apps"], r["spec"]["steps"], r["train_s"]) for k, r in R.items()})
print("sha256:", json.dumps(sha, indent=0))
