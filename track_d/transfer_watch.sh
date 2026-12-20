#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=5 CORES=6-11
until test -s ../capacity/panel/transitions-v1/pretrain-41.json; do
  python3 -c 'from track_d.control import start; start()'
  sleep 120
done
THREADS=1 /usr/bin/time -v bash track_d/cpu.sh track_d.pretrain_report > ../pretrain-final.tmp 2>> ../pretrain-report.log
mv ../pretrain-final.tmp ../pretrain-final.json
until test -s ../transfer/selection.json && { grep -q '"confirm": false' ../transfer/selection.json || test -s ../transfer/transfer-confirm.done; }; do
  python3 -c 'from track_d.control import start; start()'
  sleep 120
done
/usr/bin/time -v bash track_d/cpu.sh track_d.transfer_eval >> ../transfer-eval.log 2>&1
