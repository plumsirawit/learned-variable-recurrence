#!/bin/bash
#SBATCH --job-name=lvr-c16v
#SBATCH --time=01:55:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=5G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
test ! -f STOP && test ! -f PAUSE || exit 2
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 LEAN_NUM_THREADS=1
export LEAN_BIN="$HOME/.elan/toolchains/leanprover--lean4---v4.35.0/bin/lean"
out=track_c/runs/$SLURM_JOB_ID
mkdir -p "$out"
git rev-parse HEAD
sha256sum track_c/{identity,certify_identity,ends,retry}.py
"$LEAN_BIN" --version
time track_c/runs/venv/bin/python -m track_c.certify_identity "track_c/runs/$1" "$out"
