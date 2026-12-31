#!/bin/bash
# Invoke only after E5 and earlier scaling work have released their tickets.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=30
test -s ../four-report-4.json
test -s ../density-29-report.json
test -s ../pretrain/confirm41.done
test -s ../transfer/selection.json
case "$1" in
  main) order="pilot-29 large-pair-29 large-repeat-29 large-repeat-41 large-pair-41 pilot-41" ;;
  long) order="pilot-long-29 pilot-long-41" ;;
  *) exit 2 ;;
esac
for arm in $order; do
  tag=joint-$arm
  if ! test -s "../disjoint/$tag.done"; then
    left=$(bash track_d/cpu.sh track_d.capacity remaining)
    if test "$left" -lt 1750; then exit 2; fi
    bash track_d/queue.sh "$tag" >> "../$tag.log" 2>&1
  fi
  test -s "../disjoint/$tag.done"
done
