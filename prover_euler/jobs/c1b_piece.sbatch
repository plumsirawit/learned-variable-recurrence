#!/bin/bash
# C1b pool search as small claim-once pieces on an RTX 2080 Ti (Amendment 1d). Array task t -> parent t%4, piece t/4
# (rank order interleaved over parents). Same cached decoder, seeds, targets, B = 8, rung L4; output format identical.
#   sbatch --array=0-47%N --export=ALL,PE_ROOT,PE_CODE,ROUND=1,SEEDS=101:102:103:104 c1b_piece.sbatch
#SBATCH -A ls_math
#SBATCH --job-name=pe-c1bpc
#SBATCH --gpus=rtx_2080_ti:1
#SBATCH --cpus-per-task=6
#SBATCH --mem-per-cpu=4g
#SBATCH --tmp=25g
#SBATCH --time=04:00:00
source "$PE_CODE/jobs/pe_common.sh"
: "${ROUND:?}" "${SEEDS:?}"; SEEDS=${SEEDS//:/,}; W=${W:-6}
PARENTS=(d842m_s1_run d842m_s2_run rln21m_s1_run2 rln21m_s2_run); PCS=($C1B_PIECES)
t=$SLURM_ARRAY_TASK_ID; P=${PARENTS[$((t % 4))]}; R=${PCS[$((t / 4))]}
pe_claim "$ROUND" "$P" "$R" || { echo "CLAIM_TAKEN r$ROUND $P $R: exiting without search"; exit 0; }
echo "C1BPIECE r=$ROUND parent=$P slots=$R seeds=$SEEDS W=$W decoder=cached max_exp=8"
if [ "$ROUND" = 1 ]; then CKPT_PATH="$PE_ROOT/programme_c_fits/$P/pass4_step72502.pt"
else CKPT_PATH="$PE_ROOT/work/c1b/ckpt/r1_student_$P.pt"; fi
echo "ckpt=$(basename "$CKPT_PATH") sha256=$(sha256sum "$CKPT_PATH" | cut -c1-16)"
pe_py; pe_gate; pe_train
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
OUT="$PE_ROOT/work/results/c1b_r${ROUND}_${P}_L4K_p${R/:/-}"; mkdir -p "$OUT"; T0=$(date +%s)
for i in $(seq 0 $((W-1))); do
  "$PE_PY" -I "$PE_CODE/pe_search.py" --bundle "$PE_ROOT/driver_bundle/unpacked" --repo "$PE_ROOT/work/repo" \
    --ckpt "$CKPT_PATH" --targets "$PE_ROOT/work/c1b/targets.jsonl" --env-repo "$PE_TRAIN_REPO" --toolchain-bin "$PE_TRAIN_TC" \
    --workdir "$TMPDIR/work/w$i" --out "$OUT/shard$i.jsonl" --seeds "$SEEDS" --slots "$R" --shard "$i/$W" --label "$P" \
    --max-exp 8 --decoder cached --trace --resume >> "$OUT/shard$i.log" 2>&1 &
done
wait
echo "PIECE_DONE wall_s=$(( $(date +%s) - T0 ))"; touch "$PE_ROOT/work/c1b/claims/r${ROUND}_${P}_${R/:/-}/done"
cat "$OUT"/shard*.log | grep '"shard"' | tail -$W || true
