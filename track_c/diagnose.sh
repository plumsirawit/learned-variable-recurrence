#!/bin/bash
#SBATCH --job-name=lvr-c10
#SBATCH --time=00:10:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=3G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
git rev-parse HEAD
sha256sum track_c/{diagnose,memory,ends}.py "$1/summary.json"
out="track_c/runs/$SLURM_JOB_ID"
time track_c/runs/venv/bin/python -m track_c.diagnose "$1" > "$out.partial"
mv "$out.partial" "$out.json"
