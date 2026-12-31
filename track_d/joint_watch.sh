#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=5 CORES=12-15,26,27
case "$1" in
  main) order="pilot-29 large-29 large-41 pilot-41" ;;
  long) order="long-29 long-41" ;;
  *) exit 2 ;;
esac
wait_for() {
  until test -s "../disjoint/joint-$1.done"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 180
  done
}
for arm in $order; do
  tag=joint-$arm
  seed=${arm##*-}
  size=${arm%-*}
  case "$size" in
    pilot) wait_for "$arm" ;;
    large) wait_for "large-pair-$seed"; wait_for "large-repeat-$seed" ;;
    long) wait_for "pilot-long-$seed" ;;
  esac
  if ! test -s "../disjoint/$tag.eval"; then
    /usr/bin/time -v bash track_d/cpu.sh track_d.joint_eval "$size" "$seed" >> "../$tag-eval.log" 2>&1
  fi
done
if test "$1" = long; then
  THREADS=1 CORES=10 /usr/bin/time -v bash track_d/cpu.sh track_d.joint_eval extended > ../joint-extended.tmp 2>> ../joint-extended.log
  mv ../joint-extended.tmp ../joint-extended.json
fi
