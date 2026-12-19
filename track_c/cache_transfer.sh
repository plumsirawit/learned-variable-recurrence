#!/bin/bash
# Download only, using the official cache utility previously built on Slurm.
set -euo pipefail
umask 077
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
cd "$base/mathlib4"
export XDG_CACHE_HOME="$base/cache" MATHLIB_CACHE_DIR="$base/cache/mathlib"
export LEAN_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export PATH="$base/lean-4.37.0-rc2-linux/bin:$PATH" GIT_TERMINAL_PROMPT=0
test "$(git rev-parse HEAD)" = 0c200c9b54fe785fbaeea52be8f47c60245788bc
test -x .lake/build/bin/cache
lake env .lake/build/bin/cache get- > "$base/transfer.log" 2>&1
tail -c 350 "$base/transfer.log"
