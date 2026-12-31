#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=1 CORES=39-40 PYTHONDONTWRITEBYTECODE=1
until test -s ../subterms/all.json; do
  python3 -c 'from track_d.control import start; start()'
  sleep 90
done
if ! test -s ../subterms/pool.json; then
  /usr/bin/time -v bash track_d/cpu.sh track_d.subterm_pool all >> ../subterm-pool-all.log 2>&1
fi
if ! test -s ../subterms/overlap.json; then
  /usr/bin/time -v bash track_d/cpu.sh track_d.subterm_overlap >> ../subterm-overlap.log 2>&1
fi
