#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=5 CORES=12-15,26,27
for seed in 17 29; do
  until test -s "../density/$seed.done" && test -s ../capacity/panel/transitions-v1/recipe-large-stage1.json; do
    python3 -c 'from track_d.control import start; start()'
    sleep 180
  done
  tag="density-$seed"
  if ! test -s "../recipes/$tag/whole.json"; then
    /usr/bin/time -v bash track_d/cpu.sh track_d.density_eval "$seed" >> "../$tag-eval.log" 2>&1
  fi
  if ! test -s "../capacity/panel/transitions-v1/$tag.json"; then
    /usr/bin/time -v bash track_d/cpu.sh track_d.transition "$tag" >> "../$tag-audit.log" 2>&1
  fi
  THREADS=1 /usr/bin/time -v bash track_d/cpu.sh track_d.density_report "$seed" > "../$tag-report.tmp" 2>> "../$tag-report.log"
  mv "../$tag-report.tmp" "../$tag-report.json"
done
