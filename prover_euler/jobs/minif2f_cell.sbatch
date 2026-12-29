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
: "${CKPT:?}" "${PANEL:?}" "${SEED:?}" "${TAG:?}"; W=${W:-8}
pe_py; pe_mini
OUT="$PE_ROOT/work/results/$TAG"; mkdir -p "$OUT"
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
T0=$(date +%s)
for i in $(seq 0 $((W-1))); do
  "$PE_PY" -I "$PE_CODE/pe_search.py" --bundle "$PE_ROOT/driver_bundle/unpacked" --repo "$PE_ROOT/work/repo" \
    --ckpt "$PE_ROOT/programme_c_fits/$CKPT/pass4_step72502.pt" --targets "$PE_ROOT/work/targets/$PANEL.jsonl" \
    --env-repo "$PE_MINI_REPO" --toolchain-bin "$PE_MINI_TC" --workdir "$TMPDIR/work/w$i" \
    --out "$OUT/shard$i.jsonl" --seed "$SEED" --shard "$i/$W" --label "$CKPT" ${SELECT:+--select "$SELECT"} \
    > "$OUT/shard$i.log" 2>&1 &
done
wait
echo "CELL_DONE wall_s=$(( $(date +%s) - T0 ))"; cat "$OUT"/shard*.log | grep '"shard"' || true
