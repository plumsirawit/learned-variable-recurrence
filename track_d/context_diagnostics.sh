#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1
for label in main additional; do
  for seed in 29 41; do
    until test -s "../context-generation/$label/report-$seed-0.json"; do
      python3 -c 'from track_d.control import start; start()'
      sleep 180
    done
  done
  if ! test -s "../context-generation/$label/likelihood.json"; then
    THREADS=4 CORES=10-13 /usr/bin/time -v bash track_d/cpu.sh track_d.context_diagnostics nll "$label" >> "../context-nll-$label.log" 2>&1
  fi
  if ! test -s "../context-generation/$label/transitions.json"; then
    THREADS=1 CORES=14-15 /usr/bin/time -v bash track_d/cpu.sh track_d.context_diagnostics states "$label" >> "../context-states-$label.log" 2>&1
  fi
done
