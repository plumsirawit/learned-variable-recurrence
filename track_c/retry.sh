#!/bin/bash
#SBATCH --job-name=lvr-c05
#SBATCH --time=03:55:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=4G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 LEAN_NUM_THREADS=1
export LEAN_BIN="$HOME/.elan/toolchains/leanprover--lean4---v4.35.0/bin/lean"
out=track_c/runs/$SLURM_JOB_ID
mkdir -p "$out"
git rev-parse HEAD
sha256sum track_c/ends.py track_c/retry.py lvr/bench_v2d2.py
"$LEAN_BIN" --version
[[ $1 == full || $1 == smoke ]]
time track_c/runs/venv/bin/python -m track_c.retry "$out" "$1"
if [[ $1 == full && -n ${TRACK_C_RECIPIENT:-} ]]; then
  if python3 track_c/mail_result.py "$out/summary.json" c05; then
    echo 'Host mail accepted'
  else
    echo 'Mail failed, send milestone via Gmail' >&2
  fi
fi
