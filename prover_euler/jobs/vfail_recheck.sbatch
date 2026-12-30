#!/bin/bash
# Ribeiro EI review aggregate: re-run the bundle's cold verifier on the C1 / C1b failed proofs to classify the
# Lean errors (CPU only; training env). Array: one task per shard of 8 parallel workers.
#SBATCH -A ls_math
#SBATCH --job-name=pe-vfrecheck
#SBATCH --cpus-per-task=8
#SBATCH --mem-per-cpu=4g
#SBATCH --tmp=30g
#SBATCH --time=02:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_train
O="$PE_ROOT/work/c1b/vfail_recheck"; mkdir -p "$O"; NS=$((8 * ${SLURM_ARRAY_TASK_COUNT:-1})); T=${SLURM_ARRAY_TASK_ID:-0}
for j in 0 1 2 3 4 5 6 7; do s=$((8 * T + j))
  python3 -I "$PE_CODE/pe_vfail_recheck.py" run "$PE_ROOT" "$PE_ROOT/driver_bundle/unpacked" "$PE_TRAIN_REPO" "$PE_TRAIN_TC" \
    "$TMPDIR/vw$j" "$O/shard$s.jsonl" "$s" "$NS" &
done; wait
