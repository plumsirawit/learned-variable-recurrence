#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export CORES=16-21 THREADS=6
if ! test -e ../demos.json; then
  /usr/bin/time -v bash track_d/cpu.sh track_d.demos >> ../recheck.log 2>&1
fi
for seed in 17 29; do
  for arm in H M S; do
    run="cont-$arm-$seed"
    if test -s "../$run/metrics.json"; then continue; fi
    /usr/bin/time -v bash track_d/cpu.sh track_d.formal --name "$run" --steps 500 --lr .0001 --seed "$seed" --arm "$arm" >> "../$run.log" 2>&1
    THREADS=3 /usr/bin/time -v bash track_d/cpu.sh track_d.dev "$run" >> "../eval-$run.log" 2>&1
    THREADS=3 bash track_d/cpu.sh track_d.rank "$run" >> "../rank-$run.log" 2>&1
    python3 -m track_d.metrics "$run" > "../$run/metrics.json"
  done
done
