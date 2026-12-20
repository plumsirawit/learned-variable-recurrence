#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=5 CORES=0-5 PYTHONDONTWRITEBYTECODE=1
for pair in pilot-29 large-29 large-41 pilot-41; do
  until test -s "../exposure/longfit-$pair.eval"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 90
  done
  if ! test -s "../exposure/densecheck-$pair.json"; then
    /usr/bin/time -v bash track_d/cpu.sh track_d.dense_boundary "${pair%-*}" "${pair#*-}" >> "../densecheck-$pair.log" 2>&1
  fi
done
