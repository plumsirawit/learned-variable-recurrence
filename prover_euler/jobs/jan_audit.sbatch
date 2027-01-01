#!/bin/bash
# January data audit + aux tables (jaudit.py). CPU only. Private outputs in $PE_ROOT/jan/aux.
#SBATCH -A ls_math
#SBATCH --job-name=pe-janaudit
#SBATCH --cpus-per-task=16
#SBATCH --mem-per-cpu=5g
#SBATCH --time=03:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
PYTHONPATH="$PE_ROOT/pylib" "$PE_PY" "$PE_CODE/jan/jaudit.py" "${V06:-/cluster/project/math/spongnakintr/lvr-v06}" \
  "$PE_ROOT/work/targets/devpanel710_plain_437.jsonl" "${AUX_OUT:-$PE_ROOT/jan/aux}" "${WEIGHTS_IN:-$PE_CODE/jan/weights_baseline.json}" 15 ${OVERLAY:+"$OVERLAY"}
