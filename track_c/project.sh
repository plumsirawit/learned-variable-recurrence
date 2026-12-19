#!/bin/bash
#SBATCH --job-name=lvr-c18
#SBATCH --time=03:55:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=5G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
test ! -f STOP && test ! -f PAUSE || exit 2
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 LEAN_NUM_THREADS=1
out=track_c/runs/$SLURM_JOB_ID
mkdir -p "$out"
git rev-parse HEAD
sha256sum track_c/{identity,certify_identity,ends,retry,project}.py
track_c/runs/venv/bin/python -m track_c.test_project
time track_c/runs/venv/bin/python -m track_c.project "track_c/runs/$1" "$out"
