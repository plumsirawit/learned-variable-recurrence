#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=16-20
until test -s ../policy-panel/confirmed.json; do
  python3 -c 'from track_d.control import start; start()'
  sleep 180
done
for key in main additional; do
  if ! test -s "../premise-groups/$key/report.json"; then
    /usr/bin/time -v bash track_d/cpu.sh track_d.premise_groups "$key" >> "../premise-groups-$key.log" 2>&1
  fi
done
