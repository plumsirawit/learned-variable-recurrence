#!/bin/bash
# C1 self-training pairs for one parent and round (CPU; training env; unchanged bundle driver).
#   sbatch --export=ALL,PE_ROOT,PE_CODE,CKPT=<dir>,ROUND=1 c1_pairs.sbatch      (ROUND=2 adds --union with the round-1 file)
#SBATCH -A ls_math
#SBATCH --job-name=pe-c1pairs
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=6g
#SBATCH --tmp=40g
#SBATCH --time=04:00:00
source "$PE_CODE/jobs/pe_common.sh"
: "${CKPT:?}" "${ROUND:?}"
pe_py; pe_train
R="$PE_ROOT/work/results"; C="$PE_ROOT/work/c1"
RES=( "$R"/c1_r${ROUND}_${CKPT}*/shard*.jsonl )
echo "C1PAIRS ckpt=$CKPT round=$ROUND result_files=${#RES[@]} rows=$(cat "${RES[@]}" | wc -l)"
U=(); [ "$ROUND" = 2 ] && U=(--union "$C/pairs_r1_$CKPT.jsonl")
"$PE_PY" -I "$PE_CODE/pe_c1_pairs.py" "$PE_ROOT/driver_bundle/unpacked" "$PE_TRAIN_REPO" "$PE_TRAIN_TC" \
  "$C/c1_targets_final.jsonl" "$TMPDIR/pairs_work" "$C/pairs_r${ROUND}_$CKPT.jsonl" "${RES[@]}" "${U[@]}"
chmod 600 "$C/pairs_r${ROUND}_$CKPT.jsonl"
