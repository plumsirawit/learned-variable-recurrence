#!/usr/bin/env python3
"""Summarize v2 probe results ($LVR_STORE/probe/*.json|log) into reports/probe_v2.md table rows."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lvr.resources import REPO, ROOT
rows = []
for f in sorted((ROOT / "probe").glob("*.log")):
    L = [json.loads(l) for l in f.read_text().splitlines()]
    d = L[-1]
    spec = json.loads((ROOT / "probe" / f"{f.stem}.json").read_text())["spec"] if (ROOT / "probe" / f"{f.stem}.json").exists() else {}
    rows.append(f"| {f.stem} | {spec.get('lr', 3e-4)} | {spec.get('pos', 'sin')} | {d['step']} | {d['loss']:.2f} | {d['iid']:.3f} | {d['ood']:.3f} | {d['iid_by_d']} |")
hdr = "| probe | lr | pos | steps | loss | IID EM | OOD EM | IID EM by difficulty |\n|---|---|---|---|---|---|---|---|"
(REPO / "reports" / "probe_v2_table.md").write_text("# v2 learnability probe — raw table (auto-generated)\n\n" + hdr + "\n" + "\n".join(rows) + "\n")
print(hdr); print("\n".join(rows))
