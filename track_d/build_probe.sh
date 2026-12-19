#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
python3 -c 'from track_d.control import start; start()'
export CUDA_VISIBLE_DEVICES="" LEAN_NUM_THREADS=1
mkdir -p ../capacity/lean
cd track_d
exec taskset -c 15 prlimit --as=34359738368 -- /tmp/lvr-spongn/elan/toolchains/leanprover--lean4---v4.37.0-rc2/bin/lean -j1 -o ../../capacity/lean/TrackDProbe.olean TrackDProbe.lean
