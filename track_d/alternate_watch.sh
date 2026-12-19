#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=5 CORES=12-15,26-27 PYTHONDONTWRITEBYTECODE=1
until test -s ../capacity/panel/transitions-v1/v1-paired.json && test -s ../capacity-compute-29-10/summary.json; do
  python3 -c 'from track_d.control import start; start()'
  sleep 120
done
if ! test -s ../capacity/panel/alternate-pair/summary.json; then
  /usr/bin/time -v bash track_d/cpu.sh track_d.capacity_metrics alternate-pair >> ../capacity-alternate-pair-eval.log 2>&1
fi
/usr/bin/time -v bash track_d/cpu.sh track_d.transition alternate-pair >> ../transition-alternate-pair.log 2>&1
