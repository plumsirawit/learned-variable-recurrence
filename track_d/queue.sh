#!/bin/bash
set -eu
umask 077
export DROOT=/tmp/lvr-spongn/track-d
cd "$DROOT/repo"
export LVR_COORD=/tmp/lvr-spongn/coordination
test -f "$LVR_COORD/READY"
echo "de56965046ecef897f2e55e23ac0bba5dc1771c02aa09a37d1822ebb4f880065  $LVR_COORD/gpucoord.py" | sha256sum -c -
export HF_HUB_OFFLINE=1 HF_HOME="$DROOT/hf" XDG_CACHE_HOME="$DROOT/cache" TORCH_HOME="$DROOT/torch"
export PYTHONDONTWRITEBYTECODE=1 TOKENIZERS_PARALLELISM=false OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python3 -c 'from track_d.control import start; start()'
exec taskset -c 30-33 python3 "$LVR_COORD/gpucoord.py" run --agent codex --name d0-mixed --hours 0.65 --isolated --sentinel-dir "$PWD" -- "$DROOT/env/bin/python" -u -m track_d.mixed
