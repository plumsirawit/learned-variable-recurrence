#!/bin/bash
#SBATCH --job-name=lvr-c07
#SBATCH --time=11:45:00
#SBATCH --cpus-per-task=3
#SBATCH --mem-per-cpu=4G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
out=track_c/runs/$SLURM_JOB_ID
mkdir -p "$out"
git rev-parse HEAD
sha256sum track_c/{ends,memory,retry}.py lvr/bench_v2d2.py
python=track_c/runs/venv/bin/python
if [[ $1 == smoke ]]; then
  "$python" -m track_c.memory "$out/101" 101 smoke
  exit
fi
[[ $1 == full && $SLURM_CPUS_PER_TASK -ge 3 ]]
pids=()
for seed in 17 29 43; do
  "$python" -m track_c.memory "$out/$seed" "$seed" full >"$out/$seed.log" 2>&1 &
  pids+=("$!")
done
fail=0
for pid in "${pids[@]}"; do wait "$pid" || fail=1; done
test "$fail" -eq 0
"$python" -m track_c.memory_report "$out"
