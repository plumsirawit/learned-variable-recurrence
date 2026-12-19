#!/bin/bash
#SBATCH --job-name=lvr-c20
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=6G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
test ! -f STOP && test ! -f PAUSE || exit 2
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
out=track_c/runs/$SLURM_JOB_ID
git rev-parse HEAD
sha256sum track_c/{utility,replicate,count,chain_report,frontier,pairs,route}.py
track_c/runs/venv/bin/python track_c/test_utility.py
time track_c/runs/venv/bin/python track_c/utility.py "$base/c08-$1" "$base/c12-$2" "$base/c14-$3" >"$out.partial"
mv "$out.partial" "$out.json"
