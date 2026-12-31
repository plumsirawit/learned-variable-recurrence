#!/bin/bash
# Explicit local opt-in. Requires a separate trusted proto worktree and cached image.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export DROOT=/tmp/lvr-spongn/track-d
test "$(git -C ../proto-ribeiro rev-parse HEAD)" = a90c3288676901bb5856f711320e2e17f0f2dd08
git -C ../proto-ribeiro diff --quiet HEAD -- src
export ELAN_HOME=/tmp/lvr-spongn/elan
export LEAN_CORPUS_DOCKER_IMAGE=sha256:ca14dc8401b66a20e1ca678268250834c5c66ac3f458dd570088bb681444ffc0
export LEAN_CORPUS_DOCKER_LIB_ROOT=/tmp/lvr-spongn/lean/prover
export PYTHONPATH="$DROOT/proto-ribeiro/src" TMPDIR="$DROOT/external" CUDA_VISIBLE_DEVICES=''
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
exec nice -n 10 taskset -c 11 "$DROOT/proto-dev/bin/python" -u -m track_d.docker_port "$@"
