#!/bin/bash
# C1b secondary analysis (CPU): D2-metric contrasts on C1b-report + train-ref, D3 with parse share (unchanged
# d23_analyze.py), and the first-step greedy change (pe_greedy_change.py). Private outputs; aggregates only.
#SBATCH -A ls_math
#SBATCH --job-name=pe-c1bana
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=8g
#SBATCH --time=00:45:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
D="$PE_ROOT/work/c1b/diag"
"$PE_PY" -I "$PE_CODE/pe_diag/d23_analyze.py" "$D/sets" "$D/scores" "$D/scores/parse.json" > "$D/analysis.json"; chmod 600 "$D/analysis.json"
python3 -I "$PE_CODE/pe_greedy_change.py" c1b="$D/scores" c1="$PE_ROOT/work/d2/scores_a" > "$D/greedy_change.json"; chmod 600 "$D/greedy_change.json"
echo DONE
