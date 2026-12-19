#!/bin/bash
#SBATCH --job-name=lvr-c03
#SBATCH --time=03:55:00
#SBATCH --cpus-per-task=3
#SBATCH --mem-per-cpu=2G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1
out=track_c/runs/$SLURM_JOB_ID
mkdir -p "$out"
git rev-parse HEAD
sha256sum track_c/ends.py lvr/bench_v2d2.py
python=track_c/runs/venv/bin/python
"$python" -c 'import numpy; print(numpy.__version__)'
if [[ $1 == smoke ]]; then
  "$python" -m track_c.ends "$out" 101 smoke
  exit
fi
[[ $1 == full && $SLURM_CPUS_PER_TASK -ge 3 ]]
pids=()
for seed in 17 29 43; do
  "$python" -m track_c.ends "$out" "$seed" full >"$out/$seed.log" 2>&1 &
  pids+=("$!")
done
fail=0
for pid in "${pids[@]}"; do
  wait "$pid" || fail=1
done
test "$fail" -eq 0
"$python" -m track_c.summarize "$out" > "$out/summary.partial"
mv "$out/summary.partial" "$out/summary.json"
if [[ -n ${TRACK_C_RECIPIENT:-} ]]; then
  if python3 track_c/mail_result.py "$out/summary.json"; then
    echo 'Host mail accepted'
  else
    echo 'Mail failed, send milestone via Gmail' >&2
  fi
fi
