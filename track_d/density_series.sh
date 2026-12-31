#!/bin/bash
# Keep one Track D ticket at a time. Four-report-4 is emitted after release.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1
until test -s ../four-report-4.json; do
  python3 -c 'from track_d.control import start; start()'
  sleep 180
done
for seed in 17 29; do
  if ! test -s "../density/$seed.done"; then
    bash track_d/queue.sh "density-$seed" >> "../density-$seed.log" 2>&1
  fi
  test -s "../density/$seed.done"
done
