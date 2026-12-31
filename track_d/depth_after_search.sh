#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1
until test -s ../restarts/curricula-29-1.done; do
  python3 -c 'from track_d.control import start; start()'
  sleep 150
done
bash track_d/depth_series.sh eight
