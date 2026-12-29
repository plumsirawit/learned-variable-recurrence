#!/bin/bash
# Website demo search trees (low priority, CPU). R-LN-21M s1 pass-4, training env, frozen harness.
#SBATCH -A ls_math
#SBATCH --job-name=pe-demo
#SBATCH --cpus-per-task=8
#SBATCH --mem-per-cpu=4g
#SBATCH --tmp=40g
#SBATCH --time=12:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py; pe_train
export OMP_NUM_THREADS=6
F="$PE_ROOT/programme_c_fits"
"$PE_PY" -I "$PE_CODE/pe_demo_search.py" "$PE_ROOT/driver_bundle/unpacked" "$PE_ROOT/work/repo" \
  "$F/rln21m_s1_run2/pass4_step72502.pt" "$PE_TRAIN_REPO" "$PE_TRAIN_TC" "$TMPDIR/demo" \
  "$PE_ROOT/work/demo_search.json" "$F/ENCODER_METADATA.json"
