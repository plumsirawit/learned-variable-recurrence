#!/bin/bash
#SBATCH --job-name=lvr-c21-report
#SBATCH --time=00:20:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=5G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
test ! -f STOP && test ! -f PAUSE || exit 2
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
out=track_c/runs/$SLURM_JOB_ID
git rev-parse HEAD
sha256sum track_c/{dispatch,dispatch_report,prefix}.py
python3 track_c/test_dispatch.py
track_c/runs/venv/bin/python track_c/test_dispatch_report.py
time track_c/runs/venv/bin/python track_c/dispatch_report.py "$base/c21-$1" >"$out.partial"
mv "$out.partial" "$out.json"
