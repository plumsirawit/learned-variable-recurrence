#!/bin/bash
# Only invoked synchronously by the serial D0 queue between released tickets.
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=30
case "$1" in
  tune) groups="tune3 tune6" ;;
  confirm) groups="confirm29 reference confirm41" ;;
  *) exit 2 ;;
esac
for seed in 17 29; do test -s "../density/$seed.done"; done
for group in $groups; do
  test ! -s "../pretrain/$group.done" || continue
  if [ "$group" = reference ]; then
    n=$(bash track_d/cpu.sh track_d.pretrain references)
    test "$n" -gt 0 || continue
  fi
  bash track_d/queue.sh "pretrain-$group" >> "../pretrain-$group.log" 2>&1
  test -s "../pretrain/$group.done"
done
if [ "$1" = tune ]; then
  bash track_d/cpu.sh track_d.pretrain select
fi
