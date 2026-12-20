#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=16-20
for seed in 29 41; do
  until test -s "../restarts/$seed.done" && test -s ../restarts/names.json; do
    python3 -c 'from track_d.control import start; start()'
    sleep 180
  done
  for draw in 0 1; do
    for size in pilot large; do
      for arm in T C; do
        tag="$size-$arm-$seed-$draw"
        if ! test -s "../restarts/$tag.json"; then
          /usr/bin/time -v bash track_d/cpu.sh track_d.restarts "$tag" >> "../restart-$tag.log" 2>&1
        fi
      done
    done
  done
  /usr/bin/time -v bash track_d/cpu.sh track_d.restart_report "$seed" > "../restart-$seed-report.tmp" 2>> "../restart-$seed-report.log"
  mv "../restart-$seed-report.tmp" "../restart-$seed-report.json"
done
