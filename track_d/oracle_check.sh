#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=2 CORES=34-35 PYTHONDONTWRITEBYTECODE=1
until test -s ../context-generation/contextfit-pilot-41.done; do
  python3 -c 'from track_d.control import start; start()'
  sleep 90
done
if ! test -s ../oracle-names/report.json; then
  /usr/bin/time -v bash track_d/cpu.sh track_d.oracle_names score >> ../oracle-check.log 2>&1
fi
