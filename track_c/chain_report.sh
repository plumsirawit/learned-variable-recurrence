#!/bin/bash
#SBATCH --job-name=lvr-c12-report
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
track_c/runs/venv/bin/python track_c/test_chain.py
if [[ $1 == yield_rank ]]; then
  sha256sum track_c/{yield_rank,replicate,count,chain_report,prefix_report,route,pairs,frontier}.py
  track_c/runs/venv/bin/python track_c/test_yield.py
  time track_c/runs/venv/bin/python track_c/yield_rank.py "$base/c08-$2" "$base/c12-$3" "$base/c14-$4" > "$out.partial"
  mv "$out.partial" "$out.json"
  exit 0
fi
if [[ $1 == replicate ]]; then
  sha256sum track_c/{replicate,count,chain_report,prefix_report,route,pairs,frontier}.py
  time track_c/runs/venv/bin/python track_c/replicate.py "$base/c08-$2" "$base/c12-$3" "$base/c14-$4" > "$out.partial"
  mv "$out.partial" "$out.json"
  exit 0
fi
[[ $1 == count || $1 == chain_report ]]
sha256sum "track_c/$1.py" track_c/{count,prefix_report,route,pairs,frontier}.py
time track_c/runs/venv/bin/python "track_c/$1.py" "$base/c08-$2" "$base/c12-$3" > "$out.partial"
mv "$out.partial" "$out.json"
