#!/bin/bash
# Wait for E11 CPU slots and use the same four cores sequentially.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=1 CORES=22-25 PYTHONDONTWRITEBYTECODE=1
while ! test -s ../supply/B/summary.json; do
  python3 -c 'from track_d.control import start; start()'
  sleep 90
done
/usr/bin/time -v bash track_d/cpu.sh track_d.supply_report > ../supply-report.tmp 2> ../supply-report.log
mv ../supply-report.tmp ../supply-report.json
/usr/bin/time -v bash track_d/cpu.sh track_d.novel H F >> ../novel-F.log 2>&1
