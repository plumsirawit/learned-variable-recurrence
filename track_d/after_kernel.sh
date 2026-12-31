#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1
until test -s ../kernel-plan/kernel-pilot-41.done; do
  python3 -c 'from track_d.control import start; start()'
  sleep 150
done
bash track_d/joint_series.sh long
