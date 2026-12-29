#!/bin/bash
# C1 pool search: one parent x a slot range of the final C1 pool x several attempt seeds, one RTX 4090,
# W parallel searches, training env (Lean v4.37.0-rc2 / Mathlib 0c200c9). Frozen harness unchanged.
#   sbatch --export=ALL,PE_ROOT,PE_CODE,CKPT=<dir>,TAG=<tag>,SEEDS=101:102:103:104,SLOTS=0:32 c1_pool.sbatch
# SEEDS uses ":" because sbatch --export splits on commas (a comma list silently keeps only the first seed).
#SBATCH -A ls_math
#SBATCH --job-name=pe-c1pool
#SBATCH --gpus=rtx_4090:1
#SBATCH --cpus-per-task=16
#SBATCH --mem-per-cpu=2900m
#SBATCH --tmp=40g
#SBATCH --time=08:00:00
source "$PE_CODE/jobs/pe_common.sh"
: "${CKPT:?}" "${TAG:?}" "${SEEDS:?}" "${SLOTS:?}"; W=${W:-8}; SEEDS=${SEEDS//:/,}
# C1b: MAXEXP=16|8 (cost ladder budget B), TRACE=1 (record transitions of closed searches), TARGETS=work/c1b/targets.jsonl
MAXEXP=${MAXEXP:-8}; TRACE=${TRACE:+--trace}; DECODER=${DECODER:-frozen}   # C1b: cached (director 29 Dec)
echo "C1POOL ckpt=$CKPT seeds=$SEEDS slots=$SLOTS W=$W max_exp=$MAXEXP trace=${TRACE:-off} decoder=$DECODER"
TARGETS=${TARGETS:-$PE_ROOT/work/c1/c1_targets_final.jsonl}
# Round 2 searches with the round-1 student: CKPT_PATH=<work/c1/ckpt/r1_student_<parent>.pt>; CKPT stays the parent name (label).
CKPT_PATH=${CKPT_PATH:-$PE_ROOT/programme_c_fits/$CKPT/pass4_step72502.pt}
echo "C1POOL ckpt_path=$(basename "$CKPT_PATH") sha256=$(sha256sum "$CKPT_PATH" | cut -c1-16)"
pe_py; pe_gate; pe_train
# 8 search processes share one 24 GB card; expandable segments limit allocator fragmentation (one CUDA OOM seen at 16 cores, 29 Dec).
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
SHARDS=${SHARDS:-$(seq 0 $((W-1)))}; RESUME=${RESUME:+--resume}
OUT="$PE_ROOT/work/results/$TAG"; mkdir -p "$OUT"
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
T0=$(date +%s)
for i in $SHARDS; do
  "$PE_PY" -I "$PE_CODE/pe_search.py" --bundle "$PE_ROOT/driver_bundle/unpacked" --repo "$PE_ROOT/work/repo" \
    --ckpt "$CKPT_PATH" --targets "$TARGETS" \
    --env-repo "$PE_TRAIN_REPO" --toolchain-bin "$PE_TRAIN_TC" --workdir "$TMPDIR/work/w$i" \
    --out "$OUT/shard$i.jsonl" --seeds "$SEEDS" --slots "$SLOTS" --shard "$i/$W" --label "$CKPT" --max-exp "$MAXEXP" --decoder "$DECODER" $TRACE $RESUME \
    >> "$OUT/shard$i.log" 2>&1 &
done
wait
echo "POOL_DONE wall_s=$(( $(date +%s) - T0 ))"; cat "$OUT"/shard*.log | grep '"shard"' || true
