#!/bin/bash
set -euo pipefail
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
tree="${C08_LOCAL:?}"
out="$base/c17-${1:-$SLURM_JOB_ID}"
export LEAN_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export PATH="$tree/lean-4.37.0-rc2-linux/bin:$PATH"
libs=$(cat "$base/lean-path")
export LEAN_PATH="${libs//"$base"/"$tree"}:$out"
mkdir -p "$out"
git rev-parse HEAD
sha256sum track_c/{TrackCProbe.lean,Chain.lean.in,Rewrite.lean.in,RewriteRegression.lean,rewrite.py,rewrite.sh,rewrite_check.sh,prefix.py} > "track_c/runs/$SLURM_JOB_ID.sha"
if [[ -e $out/code.sha ]]; then
  cmp "$out/code.sha" "track_c/runs/$SLURM_JOB_ID.sha"
else
  cp "track_c/runs/$SLURM_JOB_ID.sha" "$out/code.sha"
fi
bash track_c/rewrite_check.sh "$out"
python3 track_c/rewrite.py "$tree/mathlib4" "$out"
date -Is
