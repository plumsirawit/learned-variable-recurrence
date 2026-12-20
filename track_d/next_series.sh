#!/bin/bash
# Single continuation after the uniform baseline, with fair isolated turns.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=30
until test -s ../four-report-4.json; do
  python3 -c 'from track_d.control import start; start()'
  sleep 120
done
for seed in 29 41; do
  if ! test -s "../restarts/$seed.done"; then
    left=$(bash track_d/cpu.sh track_d.capacity remaining)
    test "$left" -gt 1750
    bash track_d/queue.sh "restart-$seed" >> "../restart-$seed.log" 2>&1
  fi
  test -s "../restarts/$seed.done"
done
bash track_d/joint_series.sh main
