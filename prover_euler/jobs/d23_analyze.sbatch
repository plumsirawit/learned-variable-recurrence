#!/bin/bash
# C1 diagnosis D2 / D3 analysis (CPU; aggregates).
#SBATCH -A ls_math
#SBATCH --job-name=pe-d23ana
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=8g
#SBATCH --time=00:45:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
D="$PE_ROOT/work/d2"; SD="$D/${OUTTAG:-scores_a}"
"$PE_PY" -I "$PE_CODE/pe_diag/d23_analyze.py" "$D/sets" "$SD" "$SD/parse.json" > "$SD/analysis.json"; chmod 600 "$SD/analysis.json"
cat "$SD/analysis.json" | head -c 400
