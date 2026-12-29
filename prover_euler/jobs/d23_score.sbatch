#!/bin/bash
# C1 diagnosis D2 / D3 scoring on one RTX 4090 (20 checkpoints). FLAGS="--d2 --d3", OUTTAG=<dir name>.
#SBATCH -A ls_math
#SBATCH --job-name=pe-d23score
#SBATCH --gpus=rtx_4090:1
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=20g
#SBATCH --time=03:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
D="$PE_ROOT/work/d2"
"$PE_PY" -I "$PE_CODE/pe_diag/d23_score.py" "$PE_ROOT/driver_bundle/unpacked" "$PE_ROOT/work/repo" "$D/ckpts.tsv" \
  "$D/sets" "$D/$OUTTAG" $FLAGS
