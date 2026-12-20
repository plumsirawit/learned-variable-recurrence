#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1
for suffix in pilot-29 large-29 large-41 pilot-41; do
  until test -s "../local-policy/rescore-$suffix.done"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 90
  done
done
exec bash track_d/depth_series.sh sixteen
