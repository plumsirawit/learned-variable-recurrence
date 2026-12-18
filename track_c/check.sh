#!/bin/bash
#SBATCH --job-name=lvr-c-tests
#SBATCH --time=00:10:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=3G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
test ! -f STOP && test ! -f PAUSE || exit 2
python=track_c/runs/venv/bin/python
git rev-parse HEAD
for script in track_c/*.sh; do bash -n "$script"; done
for path in track_c/test_*.py track_c/{schedule,audit_search,epoch_check,setup_check}.py; do
  echo "$path"
  case "$path" in
    track_c/test_ends.py|track_c/test_memory.py|track_c/test_retry.py|track_c/test_identity.py|track_c/test_project.py)
      name="${path%.py}"
      "$python" -m "${name//\//.}" ;;
    *) "$python" "$path" ;;
  esac
done
"$python" - <<'PY'
from pathlib import Path
import json
import csv
for p in Path("reports/track_c/experiments").glob("*.json"):
    json.loads(p.read_text())
with open("reports/track_c/ledger.tsv") as f:
    for i,row in enumerate(csv.reader(f,delimiter="\t"),1):
        assert len(row)==5, (i,row)
print("All Track C smoke tests and report format checks passed")
PY
