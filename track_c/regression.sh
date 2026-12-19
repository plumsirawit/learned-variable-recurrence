#!/bin/bash
#SBATCH --job-name=lvr-integration-tests
#SBATCH --time=00:18:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=6G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export CUDA_VISIBLE_DEVICES=""
bash track_c/check.sh
"${REGRESSION_PYTHON:-track_c/runs/regression/bin/python}" -m pytest -q tests
