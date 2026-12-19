#!/bin/bash
#SBATCH --job-name=lvr-pilot-smoke
#SBATCH --time=00:12:00
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=10G
#SBATCH --output=track_c/runs/%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
test ! -f STOP && test ! -f PAUSE || exit 2
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
export LEAN_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export PATH="$base/lean-4.37.0-rc2-linux/bin:$PATH"
export LEAN_PATH="$(cat "$base/lean-path")"
PYTHONPATH=track_c:scripts python3 - "$base" <<'PY'
import os,sys
from pathlib import Path
from types import SimpleNamespace
import pilot_features as pf
import pilot_manifest as pm
import mathlib_dataset as md
tmp=Path(os.environ['TMPDIR'])
env=SimpleNamespace(MATHLIB=Path(sys.argv[1])/'mathlib4', ENV=os.environ)
rows=pm.select(env.MATHLIB,md.split_of)[:16]
pf.build(env,tmp,True)
features,s=pf.extract(env,tmp,rows[0]['file'],{r['decl_line'] for r in rows},True)
print(len(features),s,[(k,v['count']) for k,v in features.items()])
assert len(features)==16
PY
