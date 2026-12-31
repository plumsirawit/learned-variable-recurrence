#!/bin/bash
# Training-depth ablation analysis (aggregates). CPU only.
#SBATCH -A ls_math
#SBATCH --job-name=pe-tdaan
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=20g
#SBATCH --time=00:30:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
W="$PE_ROOT/work/pdn"; export PD_DS="$W/ds" PD_RUNS="$W/runs"
cd "$PE_CODE/pd_fp16"; "$PE_PY" tda_analyze.py "$W" "$PE_ROOT/logs" "$W/tda_analysis.json"; chmod 600 "$W/tda_analysis.json"
