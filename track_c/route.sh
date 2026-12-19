#!/bin/bash
#SBATCH --job-name=lvr-c04-route
#SBATCH --time=00:30:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=10G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
out=track_c/runs/$SLURM_JOB_ID
git rev-parse HEAD
python3 --version
sha256sum track_c/route.py track_c/analyze.py "$1"
python3 track_c/test_analyze.py
track_c/runs/venv/bin/python track_c/test_route.py
time track_c/runs/venv/bin/python track_c/route.py "$1" > "$out.partial"
mv "$out.partial" "$out.json"
