#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
test "$(git -C ../proto rev-parse HEAD)" = 427d89d2de790fbad7bdb7290aea5d2d3b920498
git -C ../proto diff --quiet HEAD -- src
export DROOT=/tmp/lvr-spongn/track-d
export PYTHONPATH="$DROOT/proto/src" ELAN_HOME=/tmp/lvr-spongn/elan TMPDIR="$DROOT/external"
export CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 LEAN_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export XDG_CACHE_HOME="$DROOT/cache" HF_HOME="$DROOT/hf" HF_HUB_OFFLINE=1
exec nice -n 10 taskset -c "${CORES:-6-9}" "$DROOT/corpus-env/bin/python" -u -m "$@"
