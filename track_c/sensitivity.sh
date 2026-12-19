#!/bin/bash
#SBATCH --job-name=lvr-c00p
#SBATCH --time=00:55:00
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
sha256sum track_c/{sensitivity,site_guard}.py
python3 track_c/test_site_guard.py
time track_c/runs/venv/bin/python track_c/sensitivity.py "$1" "track_c/runs/$2.json" \
  "$base/c08-$3" "$base/c12-$4" "$base/c14-$5" "$base/c17-$6" "$base/c19-$7" "$base/c21-$8" >"$out.partial"
mv "$out.partial" "$out.json"
