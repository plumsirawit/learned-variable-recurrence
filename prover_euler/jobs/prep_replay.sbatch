#!/bin/bash
# Regenerate the replay stream encoding (rows.jsonl -> prep_full) from the pinned pairs view.
#SBATCH -A ls_math
#SBATCH --job-name=pe-prep
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=16g
#SBATCH --tmp=20g
#SBATCH --time=03:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
A="$PE_ROOT/work/anc12"; mkdir -p "$A"
ln -sfn "$PE_ROOT/datasets/LVR-FormalMath-v0.4@462fc86c91cb/pairs" "$A/pairs"
B="$PE_ROOT/driver_bundle/unpacked"
"$PE_PY" -I "$PE_CODE/pe_run_anc12.py" "$B" "$PE_ROOT/work/repo" "$A" scan.py
"$PE_PY" -I "$PE_CODE/pe_run_anc12.py" "$B" "$PE_ROOT/work/repo" "$A" prep.py
"$PE_PY" -I - "$A" "$B/metadata" <<'PY'
import json,sys,os
mine=json.load(open(os.path.join(sys.argv[1],"prep_full","prep_stats.json"))) if os.path.exists(os.path.join(sys.argv[1],"prep_full","prep_stats.json")) else None
ref=json.load(open(os.path.join(sys.argv[2],"prep_stats_full.json")))
print("prep_stats present:", mine is not None)
if mine:
    keys=[k for k in ref if k not in ("wall_s",)]
    print({k: mine.get(k)==ref[k] for k in keys})
for f in ("stats.json",):
    p=os.path.join(sys.argv[1],f); r=os.path.join(sys.argv[2],f)
    if os.path.exists(p): print(f, "identical" if json.load(open(p))==json.load(open(r)) else "DIFFERS")
PY
ls -la "$A" "$A/prep_full" 2>/dev/null | head -30
