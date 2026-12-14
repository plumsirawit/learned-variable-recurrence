#!/usr/bin/env python3
"""v2-C ledger: one row per finished core run (test metrics, params, time) -> reports/v2C/ledger.tsv."""
import json
from pathlib import Path

RUNS = Path("/tmp/lvr-spongn/runs_v2c")
OUT = Path(__file__).resolve().parent.parent / "reports" / "v2C" / "ledger.tsv"
cols = ["run", "task", "arm", "seed", "steps", "n_params_total", "n_params_active", "train_s"]
rows = []
for f in sorted(RUNS.glob("c*_s1[789]/result.json")):
    r = json.load(open(f)); sp = r["spec"]
    base = {"run": f.parent.name, "task": sp["task"] + (str(sp["mod"]) if sp["task"] == "expr" else ""),
            "arm": f.parent.name.split("_")[1], "seed": sp["seed"], "steps": sp["steps"],
            "n_params_total": r.get("n_params_total"), "n_params_active": r.get("n_params_active"),
            "train_s": r.get("train_s")}
    base.update({k: v for k, v in r["test"].items()})
    rows.append(base)
keys = cols + sorted({k for r in rows for k in r} - set(cols))
OUT.parent.mkdir(parents=True, exist_ok=True)
with open(OUT, "w") as fh:
    fh.write("\t".join(keys) + "\n")
    for r in rows:
        fh.write("\t".join("" if r.get(k) is None else str(r.get(k)) for k in keys) + "\n")
print(f"{len(rows)} runs -> {OUT}")
