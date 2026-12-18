#!/bin/bash
#SBATCH --job-name=lvr-c01-source
#SBATCH --time=00:45:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=4G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
out=track_c/runs/$SLURM_JOB_ID
git rev-parse HEAD
src="$HOME/.elan/toolchains/leanprover--lean4---v4.35.0/src/lean"
time python3 track_c/source.py "$1" "$src" "$out.raw"
for script in schedule analyze; do
  time python3 track_c/"$script".py "$out.raw" > "$out.partial"
  mv "$out.partial" "$out.$script.json"
done
