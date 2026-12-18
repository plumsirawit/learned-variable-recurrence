#!/bin/bash
set -euo pipefail
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
tree="${C08_LOCAL:?}"
out="$base/c00s-$SLURM_JOB_ID"
mkdir "$out"
git rev-parse HEAD
sha256sum track_c/{span,site_guard,gate,prefix}.py track_c/{ProofSpan,SpanFixture}.lean
python3 track_c/test_span.py
bash track_c/span_check.sh
export LEAN_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export PATH="$tree/lean-4.37.0-rc2-linux/bin:$PATH"
libs=$(cat "$base/lean-path")
export LEAN_PATH="${libs//"$base"/"$tree"}:$TMPDIR"
python3 track_c/span.py "$tree/mathlib4" "$out" "track_c/runs/$SLURM_JOB_ID.json" \
    "$base/c19-$1" "$base/c21-$2"
