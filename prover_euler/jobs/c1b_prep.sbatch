#!/bin/bash
# C1b split and pool file (CPU, seconds). sbatch --export=ALL,PE_ROOT,PE_CODE c1b_prep.sbatch
#SBATCH -A ls_math
#SBATCH --job-name=pe-c1bprep
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=4g
#SBATCH --time=00:15:00
set -euo pipefail; umask 077
W="$PE_ROOT/work"
python3 -I "$PE_CODE/pe_c1b_prep.py" "$W/d2/sets/d2_slice.jsonl" "$W/c1/c1_targets_proposal.jsonl" \
  "$W/c1/eligibility_status.json" "$W/c1b"
