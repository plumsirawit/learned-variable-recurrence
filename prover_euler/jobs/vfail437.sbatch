#!/bin/bash
# Diagnose the 4.37 re-baseline cold-verification failures (Dante, after check-in 61). CPU only; aggregates only.
#SBATCH -A ls_math
#SBATCH --job-name=pe-vf437
#SBATCH --cpus-per-task=16
#SBATCH --mem-per-cpu=6g
#SBATCH --tmp=60g
#SBATCH --time=03:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_train
T="$PE_ROOT/work/targets"
BODY_STRICT="$PE_ROOT/evaldev437/${STRICT_BODY:-driver_body_437_strict.lean}" VF_DUMP="$PE_ROOT/work/vfail437_dump.jsonl" \
  python3 -I "$PE_CODE/pe_vfail437.py" "$PE_ROOT/driver_bundle/unpacked" "$PE_TRAIN_REPO" "$PE_TRAIN_TC" \
  "$PE_ROOT/evaldev437/driver_body_437.lean" "$PE_ROOT/work/results" "$T/devpanel710_plain_437.jsonl" \
  "$T/devpanel710_module_437.jsonl" "$T/miniF2F_Valid.jsonl" "$TMPDIR/vf" 14
