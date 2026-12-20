#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export CORES=11-14 THREADS=1 PYTHONDONTWRITEBYTECODE=1
for key in main additional; do
  if ! test -s "../kernel-selector/$key/report.json"; then
    /usr/bin/time -v bash track_d/cpu.sh track_d.kernel_actions "$key" >> "../kernel-actions-$key.log" 2>&1
  fi
done
