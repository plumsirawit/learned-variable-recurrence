#!/bin/bash
# 4.37 re-baseline cell (Dante's answers a-c): one checkpoint x one panel on one RTX 4090, W parallel searches,
# Lean v4.37.0-rc2 / Mathlib 0c200c9b (env-train), bundle search unchanged (pe_search --driver-body: error-capture
# port + pe_lean437 shim), same search settings as the 4.24 cells (seed 41, B = 8, k = 8, cached decoder).
#   sbatch --export=ALL,PE_CODE,CKPT_PATH=<.pt>,LABEL=<name>,PANEL=valid|dev,TAG=<tag>[,BODY=v2|port|bundle][,SELECT=<file>] rb437_cell.sbatch
#SBATCH -A ls_math
#SBATCH --job-name=pe-rb437
#SBATCH --gpus=rtx_4090:1
#SBATCH --cpus-per-task=16
#SBATCH --mem-per-cpu=3500m
#SBATCH --tmp=60g
#SBATCH --time=06:00:00
source "$PE_CODE/jobs/pe_common.sh"
: "${CKPT_PATH:?}" "${LABEL:?}" "${PANEL:?}" "${TAG:?}"; W=${W:-8}; SEED=${SEED:-41}; BODY=${BODY:-v2}
pe_py; pe_gate; pe_train
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
case "$PANEL" in
  valid) TGT="$PE_ROOT/work/targets/miniF2F_Valid.jsonl" ;;
  dev)   TGT="$PE_ROOT/work/targets/devpanel710_plain_437.jsonl"; SELECT=${SELECT:-$PE_ROOT/work/targets/devpanel710_usable_437.txt} ;;
  *) echo "bad PANEL"; exit 2 ;;
esac
case "$BODY" in
  v2)     DB="$PE_ROOT/evaldev437/driver_body_437_v2.lean" ;;     # default from check-in 63 (Dante): sha256 e7ca8fc10b8d3295...
  port)   DB="$PE_ROOT/evaldev437/driver_body_437.lean" ;;
  bundle) DB="$PE_ROOT/driver_bundle/unpacked/code/evaldev/driver_body.lean" ;;    # parity arm: shim only
  *) echo "bad BODY"; exit 2 ;;
esac
echo "RB437 label=$LABEL panel=$PANEL body=$BODY ckpt=$(basename "$CKPT_PATH") sha256=$(sha256sum "$CKPT_PATH" | cut -c1-16) body_sha=$(sha256sum "$DB" | cut -c1-16)"
OUT="$PE_ROOT/work/results/$TAG"; mkdir -p "$OUT"; chmod 700 "$OUT"
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
T0=$(date +%s)
for i in $(seq 0 $((W-1))); do
  "$PE_PY" -I "$PE_CODE/pe_search.py" --bundle "$PE_ROOT/driver_bundle/unpacked" --repo "$PE_ROOT/work/repo" \
    --ckpt "$CKPT_PATH" --targets "$TGT" --env-repo "$PE_TRAIN_REPO" --toolchain-bin "$PE_TRAIN_TC" \
    --workdir "$TMPDIR/work/w$i" --out "$OUT/shard$i.jsonl" --seed "$SEED" --shard "$i/$W" --label "$LABEL" \
    --decoder cached --driver-body "$DB" --log-fail ${SELECT:+--select "$SELECT"} --resume \
    > "$OUT/shard$i.log" 2>&1 &
done
wait
echo "CELL_DONE wall_s=$(( $(date +%s) - T0 ))"; cat "$OUT"/shard*.log | grep '"shard"' || true
