#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=10
for path in ../local-policy/rescore-{pilot,large}-{29,41}.done ../policy-panel/confirmed.json; do
  until test -s "$path"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 180
  done
done
/usr/bin/time -v bash track_d/cpu.sh track_d.policy_report >> ../policy-report.log 2>&1
bash track_d/cpu.sh track_d.policy_report table > ../policy-summary.tmp
mv ../policy-summary.tmp ../policy-summary.tsv
