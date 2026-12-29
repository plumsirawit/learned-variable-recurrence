#!/bin/bash
# C1b self pairs for one parent x round from traced pool results (CPU, pure Python, no Lean).
#   sbatch --export=ALL,PE_ROOT,PE_CODE,CKPT=<parent>,ROUND=1|2,A=6|4,GLOB=<results glob under work/results> c1b_pairs.sbatch
#SBATCH -A ls_math
#SBATCH --job-name=pe-c1bpairs
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=8g
#SBATCH --time=00:30:00
set -euo pipefail; umask 077
: "${CKPT:?}" "${ROUND:?}" "${A:?}" "${GLOB:?}"
C="$PE_ROOT/work/c1b"; U=(); [ "$ROUND" = 2 ] && U=(--union "$C/pairs_r1_$CKPT.jsonl")
python3 -I "$PE_CODE/pe_c1b_pairs.py" --attempts "$A" --out "$C/pairs_r${ROUND}_$CKPT.jsonl" "${U[@]}" \
  $(ls $PE_ROOT/work/results/$GLOB) | tee "$C/pairs_r${ROUND}_$CKPT.stats.json"
