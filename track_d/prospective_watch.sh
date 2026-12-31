#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=5 CORES=0-5
wait_for_track_d_receipt() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 180
  done
}
wait_for_track_d_receipt ../capacity/panel/transitions-v1/prospective-controls.json
case "${1:-initial}" in
  initial) families="selected joint" ;;
  extended) families="kernel long"; wait_for_track_d_receipt ../prospective-joint.json ;;
  *) exit 2 ;;
esac
for family in $families; do
  group="prospective-$family"
  case "$family" in
    selected) wait_for_track_d_receipt ../pretrain-final.json ;;
    joint) wait_for_track_d_receipt ../disjoint/joint-pilot-41.eval ;;
    kernel) wait_for_track_d_receipt ../kernel-summary.json ;;
    long) wait_for_track_d_receipt ../joint-extended.json ;;
  esac
  for seed in 29 41; do
    if ! test -s "../capacity/panel/transitions-v1/$group-$seed.json"; then
      /usr/bin/time -v bash track_d/cpu.sh track_d.prospective "$family-$seed" >> "../$group-$seed.log" 2>&1
    fi
  done
  if ! test -s "../$group.json"; then
    THREADS=1 /usr/bin/time -v bash track_d/cpu.sh track_d.prospective_report "$family" > "../$group.tmp" 2>> "../$group.log"
    mv "../$group.tmp" "../$group.json"
  fi
done
