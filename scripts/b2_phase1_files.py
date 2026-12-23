#!/usr/bin/env python3
"""B2 Phase I derived files (from b2_extract.py output). Usage: b2_phase1_files.py EXTRACT_DIR
  axh.jsonl.gz      exposure control A+x: (goal, human tactic) for every collected positive state that has a human
                    tactic at exactly that goal (same states as B, human labels only)
  ei_nosym.jsonl.gz C-nosym: EI steps of theorems NOT solved by the symbolic control
  sel_panel.jsonl   lr-selection panel: 200 train-split theorems from files outside every collection pool (seed 7)"""
import gzip, json, random, sys
from pathlib import Path
D = Path(sys.argv[1])
rd = lambda p: [json.loads(l) for l in gzip.open(p, "rt")]
pos = {r["goal"] for r in rd(D / "pos.jsonl.gz")}
H = {}
for l in gzip.open("/tmp/lvr-spongn/mathlib_ds/train.jsonl.gz", "rt"):
    r = json.loads(l); g = r.get("goals") or r.get("goal")
    if g in pos:
        t = r["tactic"].strip()
        if t and len(r["tactic"]) <= 192: H.setdefault(g, set()).add(t)
axh = [{"goal": g, "tactic": t} for g in sorted(H) for t in sorted(H[g])]
ei = rd(D / "ei.jsonl.gz"); nos = [r for r in ei if not r["sym"]]
for name, rows in (("axh", axh), ("ei_nosym", nos)):
    with gzip.open(D / f"{name}.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
used = set()
for p in Path("/tmp/lvr-spongn/runs_b2").glob("pool_*.jsonl"):
    used |= {json.loads(l)["file"] for l in open(p)}
thms = [json.loads(l) for l in open("/tmp/lvr-spongn/mathlib_ds/train_theorems.jsonl")]
cand = [t for t in thms if t["file"] not in used]
random.Random(7).shuffle(cand)
files, sel = set(), []
for t in cand:                      # at most 2 theorems per file, to spread the panel
    if sum(1 for s in sel if s["file"] == t["file"]) < 2: sel.append(t)
    if len(sel) == 200: break
with open(D / "sel_panel.jsonl", "w") as f:
    for t in sel: f.write(json.dumps(t) + "\n")
print(json.dumps({"pos_states": len(pos), "axh_states": len(H), "axh_rows": len(axh), "ei_rows": len(ei),
                  "ei_nosym_rows": len(nos), "pool_files_excluded": len(used), "sel_panel": len(sel),
                  "sel_files": len({s['file'] for s in sel})}))
