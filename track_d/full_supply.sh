#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=11-12
test -s ../local-supply/audit-2048.json
if ! test -s ../local-supply/summary-16384.json; then
  /usr/bin/time -v bash track_d/cpu.sh track_d.local_supply 16384 >> ../supply-local-16384.log 2>&1
fi
if ! test -s ../local-supply/audit-16384.json; then
  /usr/bin/time -v bash track_d/cpu.sh track_d.supply_confirm 16384 >> ../confirm-local-16384.log 2>&1
fi
