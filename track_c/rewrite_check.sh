#!/bin/bash
#SBATCH --job-name=lvr-c17-check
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
  cat track_c/Rewrite.lean.in ) > "$target/TrackCProbe.lean"
cp track_c/RewriteRegression.lean "$target/"
cd "$target"
lean --version
LEAN_PATH="$PWD" lean -j1 -o TrackCProbe.olean TrackCProbe.lean
LEAN_PATH="$PWD" lean -j1 -DElab.async=false RewriteRegression.lean > reg.log
python3 - <<'PY'
from pathlib import Path
import json
a,b,c = [json.loads(s[6:]) for s in Path("reg.log").read_text().splitlines() if s.startswith("PROBE ")]
assert a["root"] and a["actions"][0]["s"]
assert a["actions"][0]["y"][2][0]=="ok"
assert a["actions"][2]["y"][0][0]=="ok"
assert b["actions"][0]["a"][0]=="ok" and b["actions"][2]["a"][0]!="ok"
assert c["root"] is None
print("Both orders, early, unknown and non-equation checks passed")
PY
