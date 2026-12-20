#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=16-20
until test -s ../curricula-29-1.json; do
  python3 -c 'from track_d.control import start; start()'
  sleep 150
done
/usr/bin/time -v bash track_d/cpu.sh track_d.policy_panel verify >> ../policy-panel.log 2>&1
/usr/bin/time -v bash track_d/cpu.sh track_d.policy_confirm >> ../policy-confirm.log 2>&1
/usr/bin/time -v bash track_d/cpu.sh track_d.local_margins e30 >> ../local-e30.log 2>&1
