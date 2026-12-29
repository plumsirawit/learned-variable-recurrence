#!/bin/bash
# Open-weight pilot (BFS-Prover-V2-7B) on one RTX Pro 6000. SMOKE=1: 3 non-benchmark C1-pool targets in the
# training env (integration test only). Otherwise: miniF2F Valid 244 at seed 41, bounded by the 4-h window.
#SBATCH -A ls_math
#SBATCH --job-name=pe-pilot
#SBATCH --gpus=pro_6000:1
#SBATCH --cpus-per-task=24
#SBATCH --mem-per-cpu=7g
#SBATCH --tmp=60g
#SBATCH --time=04:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
M="$PE_ROOT/models/BFS-Prover-V2-7B@533d59fc6b5e"
OUT="$PE_ROOT/work/results/pilot"; mkdir -p "$OUT"
if [ "${SMOKE:-0}" = 1 ]; then
  # Several smoke submissions may be queued on different GPU types: the first to start takes the lock, the rest exit.
  mkdir "$PE_ROOT/work/pilot_smoke.lock.${SMOKE_TAG:-r2}" 2>/dev/null || { echo "SMOKE_SKIPPED another smoke already started"; exit 0; }
  WD="$PE_ROOT/work/pilot_smoke_wd_$SLURM_JOB_ID"; mkdir -p "$WD"
  pe_train
  "$PE_PY" -I -c 'import json,sys
rows=[r for r in map(json.loads,open(sys.argv[1])) if r["eligible"]][:3]
open(sys.argv[2],"w").write("".join(json.dumps(r)+"\n" for r in rows))' "$PE_ROOT/work/c1/c1_targets_proposal.jsonl" "$TMPDIR/smoke.jsonl"
  "$PE_PY" -I "$PE_CODE/pe_pilot_run.py" "$PE_ROOT/driver_bundle/unpacked" "$M" "$TMPDIR/smoke.jsonl" \
     "$PE_TRAIN_REPO" "$PE_TRAIN_TC" "$WD" "$OUT/smoke_$SLURM_JOB_ID.jsonl" 3 1500
  for v in "$WD"/w*/verify_*.lean; do [ -f "$v" ] || continue
    echo "== verify diag $(basename $v)"; (cd "$PE_TRAIN_REPO" && PATH="$PE_TRAIN_TC:$PATH" lake env lean "$v" 2>&1 | grep -A6 ": error" | head -20 | cut -c1-300) || true; done
else
  pe_mini
  "$PE_PY" -I "$PE_CODE/pe_pilot_run.py" "$PE_ROOT/driver_bundle/unpacked" "$M" "$PE_ROOT/work/targets/miniF2F_Valid.jsonl" \
     "$PE_MINI_REPO" "$PE_MINI_TC" "$TMPDIR/work" "$OUT/minif2f_valid_seed41.jsonl" ${THREADS:-20} ${BOUND_S:-13800}
fi
