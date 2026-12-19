#!/bin/bash
#SBATCH --job-name=lvr-c01
#SBATCH --time=00:45:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=6G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 LEAN_NUM_THREADS=1
cd "${SLURM_SUBMIT_DIR:?}"
test ! -f STOP && test ! -f PAUSE || exit 2
out=track_c/runs/$SLURM_JOB_ID
lean="$HOME/.elan/toolchains/leanprover--lean4---v4.35.0/bin/lean"
date -Is
git rev-parse HEAD
sha256sum track_c/{Collect.lean,collect.sh}
"$lean" --version
export MODE=${1:-smoke}
time "$lean" -j1 track_c/Collect.lean > "$out.partial" || { tail -15 "$out.partial"; exit 1; }
grep -q '^DONE' "$out.partial"
mv "$out.partial" "$out.raw"
tail -1 "$out.raw"
date -Is
