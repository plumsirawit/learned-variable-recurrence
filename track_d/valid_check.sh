#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export CORES=12-14 THREADS=1
for stage in symbolic Distill RL; do
  if test -s "../valid-checks/$stage/summary.json"; then continue; fi
  if [ "$stage" != symbolic ]; then
    while ! test -s "../valid/$stage-240.json"; do
      python3 -c 'from track_d.control import start; start()'
      sleep 120
    done
  fi
  /usr/bin/time -v bash track_d/cpu.sh track_d.valid "$stage" >> "../valid-$stage-check.log" 2>&1
done
