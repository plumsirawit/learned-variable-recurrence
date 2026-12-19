#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=1 CORES=1-4 PYTHONDONTWRITEBYTECODE=1
test -s ../diversity/wide-J/slots.json
/usr/bin/time -v bash track_d/cpu.sh track_d.sampling name8 >> ../sampling-names.log 2>&1
until test -s ../diversity/draw-compute-29-1/batch-448.json; do
  python3 -c 'from track_d.control import start; start()'
  sleep 120
done
/usr/bin/time -v bash track_d/cpu.sh track_d.sampling verify >> ../sampling-eval.log 2>&1
