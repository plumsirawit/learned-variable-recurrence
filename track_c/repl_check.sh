#!/bin/bash
# Invoked by local_prefix.sh after staging rc2. No main branch checkout.
set -euo pipefail
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
tree="${C08_LOCAL:?}"
test "$(git -C "$base/repl" rev-parse HEAD)" = 7cd717a51e67c03a812db605c9a3478b3c1d6bce
mkdir "$tree/repl" "$tree/driver"
git -C "$base/repl" archive HEAD | tar -C "$tree/repl" -xf -
git archive 1fc45e44242cfbea65481e22567c10106670c315d9507c2242422a0d28c01594 scripts/{m4_search,trace_mathlib,fail_extract,mathlib_dataset}.py lvr/lean_repl.py | tar -C "$tree/driver" -xf -
export PATH="$tree/lean-4.37.0-rc2-linux/bin:$PATH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 LEAN_NUM_THREADS=2
git rev-parse HEAD
(cd "$tree/repl" && lake build)
libs=$(cat "$base/lean-path")
export LEAN_PATH="${libs//"$base"/"$tree"}"
export LEAN_NUM_THREADS=1
python3 track_c/repl_check.py "$tree" "track_c/runs/$SLURM_JOB_ID.json"
