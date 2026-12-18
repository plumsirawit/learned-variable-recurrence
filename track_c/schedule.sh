#!/bin/bash
#SBATCH --job-name=lvr-c02-schedule
#SBATCH --time=00:30:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=3G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
out=track_c/runs/$SLURM_JOB_ID
git rev-parse HEAD
python3 --version
sha256sum track_c/schedule.py track_c/analyze.py "$1"
python3 track_c/test_analyze.py
time python3 track_c/schedule.py "$1" > "$out.partial"
mv "$out.partial" "$out.json"
