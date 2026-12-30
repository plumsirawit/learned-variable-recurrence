#!/bin/bash
# C1b secondary (prereg 13228254): C1b-report NLL (D2 metric) + D2 train-ref + D3 on parent / r1 / r2 student and
# control of one parent (PARENT=<label>), scored with the unchanged C1 D2/D3 scorer. Private outputs.
#SBATCH -A ls_math
#SBATCH --job-name=pe-c1bdiag
#SBATCH --gpus=rtx_4090:1
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=20g
#SBATCH --time=01:30:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
D="$PE_ROOT/work/c1b/diag"; echo "DEVICE $(nvidia-smi --query-gpu=name --format=csv,noheader) job=$SLURM_JOB_ID"
"$PE_PY" -I "$PE_CODE/pe_diag/d23_score.py" "$PE_ROOT/driver_bundle/unpacked" "$PE_ROOT/work/repo" "$D/ckpts_$PARENT.tsv" \
  "$D/sets" "$D/scores_$PARENT" --d2 --d3
