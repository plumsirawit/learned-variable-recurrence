#!/bin/bash
# C1 fine-tune, one parent x one arm (student | control) x one round, on one RTX 4090 (prereg §3.4-3.5).
#   sbatch --export=ALL,PE_ROOT,PE_CODE,CKPT=<parent dir>,KIND=student|control,ROUND=1|2 c1_ft.sbatch
# Round 1 starts from the parent pass-4 checkpoint (model + optimizer); round 2 from this arm's round-1 output.
# Student self-pairs: pairs_r<ROUND>_<parent>.jsonl (round 2 = union). Divergence ref: parent pass-4 mean loss.
#SBATCH -A ls_math
#SBATCH --job-name=pe-c1ft
#SBATCH --gpus=rtx_4090:1
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=30g
#SBATCH --time=04:00:00
source "$PE_CODE/jobs/pe_common.sh"
: "${CKPT:?}" "${KIND:?}" "${ROUND:?}"
pe_py
F="$PE_ROOT/programme_c_fits/$CKPT"; C="$PE_ROOT/work/c1"; mkdir -p "$C/ckpt"
S=$(echo "$CKPT" | sed -E 's/.*_s([0-9]+)_.*/\1/')
REF=$("$PE_PY" -I -c 'import json,sys
print([e for e in map(json.loads,open(sys.argv[1])) if e.get("event")=="pass_end" and e.get("pass")==4][0]["mean_loss"])' "$F/run_log.jsonl")
if [ "$ROUND" = 1 ]; then PARENT="$F/pass4_step72502.pt"; else PARENT="$C/ckpt/r1_${KIND}_$CKPT.pt"; fi
SP=(); [ "$KIND" = student ] && SP=(--self-pairs "$C/pairs_r${ROUND}_$CKPT.jsonl")
echo "C1FT ckpt=$CKPT seed=$S kind=$KIND round=$ROUND ref_loss=$REF"
"$PE_PY" -I "$PE_CODE/pe_c1_finetune.py" --repo "$PE_ROOT/work/repo" --prep "$PE_ROOT/work/anc12/prep_full" \
  --parent "$PARENT" --parent-seed "$S" --round "$ROUND" --arm-kind "$KIND" "${SP[@]}" \
  --out "$C/ckpt/r${ROUND}_${KIND}_$CKPT.pt" --updates 2000 --parent-pass4-loss "$REF"
