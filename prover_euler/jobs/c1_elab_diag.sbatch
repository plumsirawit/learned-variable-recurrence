#!/bin/bash
#SBATCH -A ls_math
#SBATCH --job-name=pe-c1-diag
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=40g
#SBATCH --time=00:40:00
source "$PE_CODE/jobs/pe_common.sh"; pe_train
D="$PE_ROOT/work/c1/diag"; mkdir -p "$D"
python3 -I - "$PE_ROOT/work/c1/c1_targets_proposal.jsonl" "$D" "${IDX:-0 1 10}" <<'PY'
import json,sys
rows=[r for r in (json.loads(l) for l in open(sys.argv[1])) if r["eligible"]]
for j in map(int,sys.argv[3].split()):
    open(f"{sys.argv[2]}/e_{j}.lean","w").write(rows[j]["text"])
PY
cd "$PE_TRAIN_REPO"; export PATH="$PE_TRAIN_TC:$PATH"
for f in "$D"/e_*.lean; do echo "=== $(basename $f)"; timeout 600 lake env lean "$f" 2>&1 | head -12 | cut -c1-400; echo "rc=${PIPESTATUS[0]}"; done
