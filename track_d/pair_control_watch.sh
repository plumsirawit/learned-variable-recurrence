#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=11
for stage in train report; do
  if test "$stage" = train; then
    input=data
    dest=frozen
  else
    input=results
    dest=results
  fi
  until test -s "../local-policy/$input.json"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 90
  done
  if ! test -s "../pair-control/$dest.json"; then
    /usr/bin/time -v bash track_d/cpu.sh track_d.pair_control "$stage" >> "../pair-control-$stage.log" 2>&1
  fi
done
