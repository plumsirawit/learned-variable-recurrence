#!/bin/bash
# Entry via local_prefix.sh pilot. Keep upstream scripts and the Lean cache unchanged.
set -euo pipefail
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
tree="${C08_LOCAL:?}"
test "$(git -C "$base/repl" rev-parse HEAD)" = 7cd717a51e67c03a812db605c9a3478b3c1d6bce
mkdir "$tree/repl" "$tree/driver"
git -C "$base/repl" archive HEAD | tar -C "$tree/repl" -xf -
git archive HEAD scripts/{m4_search,trace_mathlib,mathlib_dataset}.py lvr/{__init__,lean_repl}.py | tar -C "$tree/driver" -xf -
export PATH="$tree/lean-4.37.0-rc2-linux/bin:$PATH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 LEAN_NUM_THREADS=2
git rev-parse HEAD
(cd "$tree/repl" && lake build)
libs=$(cat "$base/lean-path")
export LEAN_PATH="${libs//"$base"/"$tree"}"
export LEAN_NUM_THREADS=1
python3 track_c/pilot.py "track_c/runs/pilot-$SLURM_JOB_ID" --euler "$tree" "$@"
