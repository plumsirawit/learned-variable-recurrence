#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
case "$1" in extra|long) ;; *) exit 1 ;; esac
bash track_d/queue.sh "$1" >> "../queue-$1.log" 2>&1
for kind in Distill RL; do
  test -e "../$1/$kind-12.json"
  THREADS=1 CORES=12-14 /usr/bin/time -v bash track_d/cpu.sh track_d.replay_mixed "$kind" "$1" >> "../$1-$kind.log" 2>&1
done
