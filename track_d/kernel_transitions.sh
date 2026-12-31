#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export CORES=16-20 THREADS=1 PYTHONDONTWRITEBYTECODE=1
for key in main additional; do
  until test -s "../kernel-selector/$key/report.json"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 150
  done
  for act in screen report; do
    /usr/bin/time -v bash track_d/cpu.sh track_d.kernel_transitions "$act" "$key" >> "../kernel-states-$key.log" 2>&1
  done
done
