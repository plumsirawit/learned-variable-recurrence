#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=19
until test -s ../recipes/large.done; do
  python3 -c 'from track_d.control import start; start()'
  sleep 90
done
for k in 2 3 4; do
  order="Distill RL"
  if [ "$k" = 3 ]; then order="RL Distill"; fi
  for model in $order; do
    dest="../valid-four/$model-draw$k/summary.json"
    if ! test -s "$dest"; then
      bash track_d/queue.sh "cutoff-$model-draw$k" >> "../four-$model-$k.log" 2>&1
    fi
    test -s "$dest"
  done
  bash track_d/cpu.sh track_d.four_report "$k" > "../four-report-$k.tmp"
  mv "../four-report-$k.tmp" "../four-report-$k.json"
done
