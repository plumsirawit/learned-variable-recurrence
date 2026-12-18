#!/bin/bash
#SBATCH --job-name=lvr-c21-check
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
  cat track_c/Dispatch.lean.in ) > "$target/TrackCProbe.lean"
cp track_c/GateRegression.lean "$target/"
cd "$target"
lean --version
export LEAN_PATH="$PWD"
lean -j1 -o TrackCProbe.olean TrackCProbe.lean
for arm in census aesop route; do
  C19_GATE="$arm" lean -j1 -DElab.async=false GateRegression.lean >"$arm.log"
done
python3 - <<'PY'
import json
from pathlib import Path
def rows(arm):
    return [json.loads(s[6:]) for s in Path(arm+".log").read_text().splitlines() if s.startswith("PROBE ")]
a,b,c = map(rows,("census","aesop","route"))
assert len(a)==len(b)==len(c)==3
assert all(len(r["actions"])==8 and r["ids"]==list(range(8)) for r in a)
assert all(r["ids"]==[6] and r["actions"][0][0]=="unavailable" for r in b)
assert c[1]["ids"]==[3,6] and c[1]["actions"][0][0]=="ok" and len(c[1]["actions"])==1
assert c[2]["ids"]==[0] and c[2]["actions"][0][0]!="ok"
print("Census, parser, complementary schedule, early closure and high-count control passed")
PY
