#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=4 CORES=30-33 PYTHONDONTWRITEBYTECODE=1
left=$(bash track_d/cpu.sh track_d.capacity remaining)
if [ "$left" -lt 2200 ]; then echo "Insufficient headroom $left seconds"; exit 0; fi
test -s ../capacity/calibration.json
test -s ../capacity-compute-29-3/summary.json || test -s ../capacity-compute-29-10/summary.json
bash track_d/queue.sh capacity-v1 >> ../capacity-v1.log 2>&1
/usr/bin/time -v bash track_d/cpu.sh track_d.corpus_select >> ../capacity-v1-select.log 2>&1
left=$(bash track_d/cpu.sh track_d.capacity remaining)
if [ "$left" -gt 1260 ]; then
  test -s ../seed29-T-10/summary.json
  bash track_d/queue.sh capacity-v1-paired >> ../capacity-v1-paired.log 2>&1
fi
echo 'E14b training complete'
