#!/bin/bash
#SBATCH --job-name=lvr-c08-report
#SBATCH --time=01:30:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=8G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
test ! -f STOP && test ! -f PAUSE || exit 2
umask 077
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
git rev-parse HEAD
sha256sum track_c/{prefix,prefix_report,route,analyze}.py
track_c/runs/venv/bin/python track_c/test_route.py
track_c/runs/venv/bin/python track_c/prefix_report.py "/cluster/scratch/$USER/lvr-track-c-437rc2/c08-$1"
