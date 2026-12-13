#!/usr/bin/env python3
"""Regenerate reports/experiment_ledger_v2.tsv from reports/v2_runs/*.json (+ reports/v2_test/*.json)."""
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr.resources import REPO, ROOT  # noqa: E402

cols = ["run_id", "task", "model", "arm", "options", "seed", "params", "updates", "examples", "dev_iid",
        "dev_ood", "dev_far", "test_iid", "test_ood", "test_far", "wall_s", "artifacts", "finished"]
rows = ["\t".join(cols)]
for f in sorted((REPO / "reports" / "v2_runs").glob("*.json")):
    r = json.loads(f.read_text()); s = r["spec"]
    t = REPO / "reports" / "v2_test" / f.name
    t = json.loads(t.read_text()) if t.exists() else {}
    opts = {k: v for k, v in s.items() if k not in ("name", "task", "model", "arm", "seed", "threads")}
    steps, bs = s.get("steps", 6000), s.get("bs", 128)
    fin = datetime.datetime.fromtimestamp(f.stat().st_mtime).astimezone().isoformat(timespec="seconds")
    vals = [s["name"], s["task"], s["model"], s["arm"], json.dumps(opts) if opts else "", s["seed"], r.get("n_params", ""),
            steps, steps * bs, r.get("dev_iid", ""), r.get("dev_ood", ""), r.get("dev_far", ""),
            t.get("test_iid", "unopened" if s["name"].startswith("v2A") else "n/a"), t.get("test_ood", ""),
            t.get("test_far", ""), r.get("wall_s", ""), str(ROOT / "runs_v2" / s["name"]), fin]
    rows.append("\t".join(str(v) for v in vals))
(REPO / "reports" / "experiment_ledger_v2.tsv").write_text("\n".join(rows) + "\n")
print(len(rows) - 1, "rows")
