#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=10
for context in true empty shift; do
  for panel in main additional; do
    label=$panel
    if test "$context" != true; then label=$context-$panel; fi
    for arm in 29-large 41-large 29-pilot 41-pilot; do
      until test -s "../prefix-ranking/$label-$arm-repeat.json"; do
        python3 -c 'from track_d.control import start; start()'
        sleep 90
      done
    done
    if ! test -s "../prefix-ranking/$label-report.json"; then
      /usr/bin/time -v bash track_d/cpu.sh track_d.prefix_report "$panel" "$context" >> "../prefix-$label.log" 2>&1
    fi
  done
  if test "$context" != empty; then
    mode=initial
    if test "$context" = shift; then mode=controls; fi
    /usr/bin/time -v bash track_d/cpu.sh track_d.prefix_table "$mode" > "../prefix-$mode.tmp" 2>> "../prefix-$mode.log"
    mv "../prefix-$mode.tmp" "../prefix-$mode.tsv"
  fi
done
