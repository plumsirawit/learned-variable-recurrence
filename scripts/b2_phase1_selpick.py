#!/usr/bin/env python3
"""B2 Phase I lr selection (prereg §3): per arm, the lr with the larger solve total (verified, sel panel, 8 exp)
summed over both training seeds; ties go to 3e-4. Writes sel/choice.json and prints the table."""
import glob, json
from pathlib import Path
SO = Path("/tmp/lvr-spongn/runs_b2/sel2"); ARMS = ["A", "Ax", "Bsamp", "Bset", "C", "Cnosym", "E", "Dtraj", "Dmin"]
def solves(n):
    return sum(1 for f in glob.glob(str(SO / n / "results_*.jsonl")) for l in open(f) if json.loads(l).get("verified"))
def count(n):
    return sum(1 for f in glob.glob(str(SO / n / "results_*.jsonl")) for l in open(f))
out = {}
for a in ARMS:
    t = {lr: [solves(f"p1_{a}_s{s}_lr{lr}") for s in (1, 2)] for lr in ("0.0001", "0.0003")}
    n = {lr: [count(f"p1_{a}_s{s}_lr{lr}") for s in (1, 2)] for lr in ("0.0001", "0.0003")}
    pick = "0.0001" if sum(t["0.0001"]) > sum(t["0.0003"]) else "0.0003"
    out[a] = {"solves": t, "theorems": n, "lr": pick}
    print(a, t, n, "->", pick)
(SO / "choice.json").write_text(json.dumps(out, indent=1) + "\n")
