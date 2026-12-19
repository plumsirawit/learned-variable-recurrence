#!/bin/bash
#SBATCH --job-name=lvr-c09
#SBATCH --time=01:30:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=5G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
test ! -f STOP && test ! -f PAUSE || exit 2
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
git rev-parse HEAD
sha256sum track_c/{pairs,analyze,route,prefix,prefix_report}.py
py=track_c/runs/venv/bin/python
"$py" track_c/test_pairs.py
path=$2
if [[ $1 == mathlib ]]; then path="/cluster/scratch/$USER/lvr-track-c-437rc2/c08-$2"; fi
out="track_c/runs/$SLURM_JOB_ID"
time "$py" track_c/pairs.py "$1" "$path" > "$out.partial"
mv "$out.partial" "$out.json"
