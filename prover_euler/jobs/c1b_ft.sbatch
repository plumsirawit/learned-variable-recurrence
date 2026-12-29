#!/bin/bash
# C1b fine-tune, one parent x KIND (student | control) x ROUND, one RTX 4090 (frozen prereg 13228254 §3.5-3.6).
#   sbatch --export=ALL,PE_ROOT,PE_CODE,CKPT=<parent dir>,KIND=student|control,ROUND=1|2[,PAIRS=..,OUTTAG=..] c1b_ft.sbatch
# Every round restarts from the parent pass-4 checkpoint (weights + AdamW state). The control reads the student's
# selection (lr_peak, update count) from r<R>_student_<parent>.pt.select.json.
#SBATCH -A ls_math
#SBATCH --job-name=pe-c1bft
#SBATCH --gpus=rtx_4090:1
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=40g
#SBATCH --time=04:00:00
source "$PE_CODE/jobs/pe_common.sh"
: "${CKPT:?}" "${KIND:?}" "${ROUND:?}"
pe_py; pe_gate
C="$PE_ROOT/work/c1b"; OUTTAG=${OUTTAG:-ckpt}; mkdir -p "$C/$OUTTAG"
S=$(echo "$CKPT" | sed -E 's/.*_s([0-9]+)_.*/\1/')
PARENT="$PE_ROOT/programme_c_fits/$CKPT/pass4_step72502.pt"
OUT="$C/$OUTTAG/r${ROUND}_${KIND}_$CKPT.pt"
EX=()
if [ "$KIND" = student ]; then EX=(--self-pairs "${PAIRS:-$C/pairs_r${ROUND}_$CKPT.jsonl}")
else EX=(--select "$C/$OUTTAG/r${ROUND}_student_$CKPT.pt.select.json")
  [ -f "${EX[1]}" ] || { echo "NO_STUDENT_SELECTION ${EX[1]##*/}"; exit 4; }; fi
echo "DEVICE_FT $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
echo "C1BFT ckpt=$CKPT seed=$S kind=$KIND round=$ROUND parent_sha=$(sha256sum "$PARENT" | cut -c1-16)"
mkdir -p "$TMPDIR/cand"
"$PE_PY" -I "$PE_CODE/pe_c1b_finetune.py" --repo "$PE_ROOT/work/repo" --prep "$PE_ROOT/work/anc12/prep_full" \
  --parent "$PARENT" --parent-seed "$S" --round "$ROUND" --kind "$KIND" "${EX[@]}" \
  --val "$C/val.jsonl" --out "$OUT" --tmp "$TMPDIR/cand"
