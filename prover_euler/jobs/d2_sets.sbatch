#!/bin/bash
# C1 diagnosis: build the seeded evaluation sets (CPU). SETS="--ref --d3train" or "--slice TRACE SELECTED".
#SBATCH -A ls_math
#SBATCH --job-name=pe-d2sets
#SBATCH --cpus-per-task=2
#SBATCH --mem-per-cpu=12g
#SBATCH --time=01:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
D="$PE_ROOT/work/d2"; mkdir -p "$D/sets"
"$PE_PY" -I "$PE_CODE/pe_diag/d2_sets.py" "$D/pairs_index.jsonl.gz" "$PE_ROOT/work/anc12/rows.jsonl" "$D/sets" $SETS
