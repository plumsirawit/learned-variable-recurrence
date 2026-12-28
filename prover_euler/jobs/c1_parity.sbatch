#!/bin/bash
#SBATCH -A ls_math
#SBATCH --job-name=pe-c1-parity
#SBATCH --gpus=rtx_4090:1
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=30g
#SBATCH --time=00:45:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
for P in d842m_s1_run rln21m_s1_run2; do
  S=$(echo $P | sed -E 's/.*_s([0-9]+)_.*/\1/')
  "$PE_PY" -I "$PE_CODE/pe_c1_finetune.py" --repo "$PE_ROOT/work/repo" --prep "$PE_ROOT/work/anc12/prep_full" \
    --parent "$PE_ROOT/programme_c_fits/$P/pass4_step72502.pt" --parent-seed $S --parity
done
