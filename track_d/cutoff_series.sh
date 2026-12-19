#!/bin/bash
# Do not create a ticket while another Track D ticket exists.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1
while ! test -e ../replicate29.log; do
  python3 -c 'from track_d.control import start; start()'
  sleep 120
done
for arm in Distill-restart Distill-continue RL-continue RL-restart; do
  if ! test -s "../cutoffs/$arm/summary.json"; then
    bash track_d/queue.sh "cutoff-$arm" >> "../cutoff-$arm.log" 2>&1
    test -s "../cutoffs/$arm/summary.json"
  fi
done
THREADS=1 CORES=15 bash track_d/cpu.sh track_d.cutoff_report > ../cutoff-report.json
