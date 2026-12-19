#!/bin/bash
set -eu
umask 077
export DROOT=/tmp/lvr-spongn/track-d
cd "$DROOT/repo"
export CUDA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1 HF_HOME="$DROOT/hf" XDG_CACHE_HOME="$DROOT/cache" TORCH_HOME="$DROOT/torch"
export PYTHONDONTWRITEBYTECODE=1 TOKENIZERS_PARALLELISM=false LEAN_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=${THREADS:-8} MKL_NUM_THREADS=${THREADS:-8}
exec nice -n 10 taskset -c "${CORES:-8-15}" "$DROOT/env/bin/python" -u -m "$@"
