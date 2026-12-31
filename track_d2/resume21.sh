#!/usr/bin/env bash
# Restart only the current CPU verification pass. No cron, downloads or training.
set -euo pipefail
umask 077
test "$(hostname -s)" = zahedi
test "$(git branch --show-current)" = track-d2-zahedi
D=/tmp/spongn/d2
export PATH="$D/env/bin:$D/lean-4.37.0-rc2-linux/bin:$PATH"
test -f "$D/queue21/first.sqlite"
test ! -e "$D/queue21/receipt.json"
test ! -e "$D/queue21/STOP"
limit=$((1797889200-$(date +%s))); test "$limit" -gt 0
test "$limit" -le 9300
systemd-run --user --collect --unit=lvr-d2-production-21 --working-directory="$PWD" \
  --property=RuntimeMaxSec="$limit" \
  --property=TimeoutStopSec=5 \
  --property=KillMode=control-group \
  --property=MemoryMax=48G \
  --property=TasksMax=4096 \
  --property=Nice=10 \
  --property=UMask=0077 \
  --setenv=CUDA_VISIBLE_DEVICES= \
  --setenv=OPENBLAS_NUM_THREADS=1 \
  --setenv=OMP_NUM_THREADS=1 \
  --setenv=RAYON_NUM_THREADS=4 \
  --setenv=PATH="$PATH" /usr/bin/taskset -c 0-7 "$D/env/bin/python" -m track_d2.production run
