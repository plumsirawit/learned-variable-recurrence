#!/bin/bash
#SBATCH --job-name=lvr-c19-check
#SBATCH --time=00:08:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=4G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
export PATH="${C08_LOCAL:-$base}/lean-4.37.0-rc2-linux/bin:$PATH"
export LEAN_NUM_THREADS=1 OMP_NUM_THREADS=1
target="${1:-track_c/runs/$SLURM_JOB_ID}"
mkdir -p "$target"
( sed '/^def test /,$d' track_c/TrackCProbe.lean
  sed '/^def menu /,$d' track_c/Chain.lean.in
  cat track_c/Gate.lean.in ) > "$target/TrackCProbe.lean"
cp track_c/GateRegression.lean "$target/"
cd "$target"
lean --version
export LEAN_PATH="$PWD"
lean -j1 -o TrackCProbe.olean TrackCProbe.lean
for arm in always count; do
  C19_GATE="$arm" lean -j1 -DElab.async=false GateRegression.lean >"$arm.log"
done
python3 - <<'PY'
import json
from pathlib import Path
def rows(arm):
    return [json.loads(s[6:]) for s in Path(arm+".log").read_text().splitlines() if s.startswith("PROBE ")]
a,b = rows("always"),rows("count")
assert [r["solved"] for r in a]==[0,2,2] and [r["solved"] for r in b]==[0,2,None]
assert b[0]["count"] is None and b[1]["count"][0]<=40 and b[2]["count"][0]>40
assert len(b[2]["actions"])==2
print("Early, keep and skip decisions passed")
PY
