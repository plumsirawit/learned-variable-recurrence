#!/bin/bash
# v2 re-baseline: v1-vs-v2 aggregates, then the cold-failure cause mix of the remaining v2 unverified. CPU only.
#SBATCH -A ls_math
#SBATCH --job-name=pe-rb437v2an
#SBATCH --cpus-per-task=16
#SBATCH --mem-per-cpu=6g
#SBATCH --tmp=60g
#SBATCH --time=02:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_train
python3 -I "$PE_CODE/pe_rb437v2_analyze.py" "$PE_ROOT/work/results" "$PE_ROOT/work/rb437v2_aggregates.json"
T="$PE_ROOT/work/targets"
VF_PREFIX=rb437v2 python3 -I "$PE_CODE/pe_vfail437.py" "$PE_ROOT/driver_bundle/unpacked" "$PE_TRAIN_REPO" "$PE_TRAIN_TC" \
  "$PE_ROOT/evaldev437/driver_body_437_v2.lean" "$PE_ROOT/work/results" "$T/devpanel710_plain_437.jsonl" \
  "$T/devpanel710_module_437.jsonl" "$T/miniF2F_Valid.jsonl" "$TMPDIR/vf" 14
