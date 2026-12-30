#!/bin/bash
# One checkpoint x miniF2F panel cell (or a selected subset) on one RTX 4090, W parallel searches.
#   sbatch --export=ALL,PE_ROOT,PE_CODE,CKPT=<dir>,PANEL=miniF2F_Valid,SEED=41,TAG=<tag>[,SELECT=<file>],W=16 minif2f_cell.sbatch
#SBATCH -A ls_math
#SBATCH --job-name=pe-cell
#SBATCH --gpus=rtx_4090:1
#SBATCH --cpus-per-task=16
#SBATCH --mem-per-cpu=2900m
#SBATCH --tmp=40g
#SBATCH --time=08:00:00
source "$PE_CODE/jobs/pe_common.sh"
: "${CKPT:?}" "${PANEL:?}" "${SEED:?}" "${TAG:?}"; W=${W:-8}; DECODER=${DECODER:-frozen}; R_TEST=${R_TEST:-3}; echo "CELL decoder=$DECODER r_test=$R_TEST"
pe_py; pe_gate; pe_mini
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True   # 8 searches per 24 GB card; allocator only, results unchanged
# C1 primary scoring: CKPT_PATH=<work/c1/ckpt/r2_<kind>_<parent>.pt>; CKPT stays the parent name (label).
CKPT_PATH=${CKPT_PATH:-$PE_ROOT/programme_c_fits/$CKPT/pass4_step72502.pt}
echo "CELL ckpt_path=$(basename "$CKPT_PATH") sha256=$(sha256sum "$CKPT_PATH" | cut -c1-16)"
OUT="$PE_ROOT/work/results/$TAG"; mkdir -p "$OUT"
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
T0=$(date +%s)
for i in $(seq 0 $((W-1))); do
  "$PE_PY" -I "$PE_CODE/pe_search.py" --bundle "$PE_ROOT/driver_bundle/unpacked" --repo "$PE_ROOT/work/repo" \
    --ckpt "$CKPT_PATH" --targets "$PE_ROOT/work/targets/$PANEL.jsonl" \
    --env-repo "$PE_MINI_REPO" --toolchain-bin "$PE_MINI_TC" --workdir "$TMPDIR/work/w$i" \
    --out "$OUT/shard$i.jsonl" --seed "$SEED" --shard "$i/$W" --label "$CKPT" --decoder "$DECODER" --r-test "$R_TEST" ${SELECT:+--select "$SELECT"} \
    > "$OUT/shard$i.log" 2>&1 &
done
wait
echo "CELL_DONE wall_s=$(( $(date +%s) - T0 ))"; cat "$OUT"/shard*.log | grep '"shard"' || true
