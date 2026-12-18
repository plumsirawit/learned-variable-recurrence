#!/bin/bash
#SBATCH --job-name=lvr-c11
#SBATCH --time=00:30:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=4G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
test ! -f STOP && test ! -f PAUSE || exit 2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
git rev-parse HEAD
ref="track_c/runs/$3.json"
sha256sum "$ref" track_c/{frontier,pairs,route,analyze,prefix_report}.py
py=track_c/runs/venv/bin/python
"$py" track_c/test_frontier.py
path=$2
if [[ $1 == mathlib ]]; then path="/cluster/scratch/$USER/lvr-track-c-437rc2/c08-$2"; fi
out=track_c/runs/$SLURM_JOB_ID
time "$py" track_c/frontier.py "$1" "$path" "$ref" > "$out.partial"
mv "$out.partial" "$out.json"
