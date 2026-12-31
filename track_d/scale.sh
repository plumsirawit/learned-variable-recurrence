#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=5
case "$1" in
  3) export CORES=1-5 rate=.0003 ;;
  10) export CORES=6-10 rate=.001 ;;
  *) exit 1 ;;
esac
for arm in small pilot long; do
  run="scale-$arm-$1"
  size="$arm"
  steps=4000
  if [ "$arm" = long ]; then size=small; steps=20000; fi
  /usr/bin/time -v bash track_d/cpu.sh track_d.formal --size "$size" --name "$run" --steps "$steps" --lr "$rate" >> "../$run.log" 2>&1
done
