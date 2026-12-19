#!/bin/bash
# One CPU writer for additional E14 readouts. Use after launching capacity_watch.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export CORES=12-15,26-27 THREADS=4 PYTHONDONTWRITEBYTECODE=1
wait_phase() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 90
  done
  python3 -c 'from track_d.control import start; start()'
}
cpu_measurement() {
  local log=$1
  shift
  /usr/bin/time -v bash track_d/cpu.sh "$@" >> "../$log.log" 2>&1
}
wait_phase ../capacity/panel/transitions-v1/paired.json
wait_phase ../capacity/panel/finisher/summary.json
CORES=16-19 cpu_measurement second-initial track_d.second_step controls primary paired
wait_phase ../capacity/panel/more/summary.json
cpu_measurement transition-more track_d.transition more
cpu_measurement second-more track_d.second_step more
wait_phase ../capacity/v1-selection.json
wait_phase ../seed29-T-10/summary.json
for tag in v1 v1-paired; do
  if [ "$tag" = v1-paired ]; then
    rate=$(python3 -c 'import json; print(json.load(open("../capacity/v1-selection.json"))["rate"])')
    wait_phase "../capacity-v1-large-29-$rate/summary.json"
  fi
  if ! test -s "../capacity/panel/$tag/summary.json"; then
    cpu_measurement "capacity-$tag-eval" track_d.capacity_metrics "$tag"
  fi
  cpu_measurement "transition-$tag" track_d.transition "$tag"
done
