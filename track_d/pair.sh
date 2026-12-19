#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export CORES=24-29 THREADS=6
for w in 192 64; do
  /usr/bin/time -v bash track_d/cpu.sh track_d.formal --name "formal-$w-17" --window "$w" >> "../formal-$w.log" 2>&1
done
