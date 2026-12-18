#!/bin/bash
#SBATCH --job-name=lvr-c16
#SBATCH --time=03:55:00
#SBATCH --cpus-per-task=3
#SBATCH --mem-per-cpu=2G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
test ! -f STOP && test ! -f PAUSE || exit 2
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1
out=track_c/runs/$SLURM_JOB_ID
mkdir -p "$out"
git rev-parse HEAD
sha256sum track_c/{ends,identity,retry,test_identity}.py lvr/bench_v2d2.py
python=track_c/runs/venv/bin/python
"$python" -m track_c.test_identity
[[ $1 == full || $1 == smoke ]]
test "$SLURM_CPUS_PER_TASK" -ge 3
time "$python" -m track_c.identity "$out" "$1" generate
pids=()
for seed in 17 29 43; do
  "$python" -m track_c.identity "$out" "$1" "$seed" >"$out/$seed.log" 2>&1 &
  pids+=("$!")
done
fail=0
for pid in "${pids[@]}"; do wait "$pid" || fail=1; done
test "$fail" -eq 0
"$python" -m track_c.identity "$out" "$1" summary
date -Is
