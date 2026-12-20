#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export CORES=18-19 THREADS=1 PYTHONDONTWRITEBYTECODE=1
for key in main additional; do
  until test -s "../kernel-selector/$key-states/report.json"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 150
  done
  if ! test -s "../state-retrieval/$key/report.json"; then
    /usr/bin/time -v bash track_d/cpu.sh track_d.state_retrieval "$key" >> "../state-retrieval-$key.log" 2>&1
  fi
done
