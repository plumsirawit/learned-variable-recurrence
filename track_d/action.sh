#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export CORES=24-29 THREADS=6
for w in 64 192; do
  run="action-$w-17"
  /usr/bin/time -v bash track_d/cpu.sh track_d.formal --name "$run" --window "$w" --weighting action >> "../$run.log" 2>&1
  THREADS=3 /usr/bin/time -v bash track_d/cpu.sh track_d.dev "$run" >> "../eval-$run.log" 2>&1
  THREADS=3 bash track_d/cpu.sh track_d.rank "$run" >> "../rank-$run.log" 2>&1
  python3 -m track_d.metrics "$run" > "../$run/metrics.json"
done
