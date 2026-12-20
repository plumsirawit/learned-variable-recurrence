#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=30
wait_for_kernel_input() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 150
  done
}
case "$1" in
  fit) wait_for_kernel_input ../depth-5.json ;;
  eval) export THREADS=5 CORES=0-5 ;;
  *) exit 2 ;;
esac
for key in pilot-29 large-29 large-41 pilot-41; do
  tag=kernel-$key
  if test "$1" = fit; then
    if ! test -s "../kernel-plan/$tag.done"; then
      left=$(bash track_d/cpu.sh track_d.capacity remaining)
      test "$left" -gt 1750
      bash track_d/queue.sh "$tag" >> "../$tag.log" 2>&1
    fi
    test -s "../kernel-plan/$tag.done"
  else
    wait_for_kernel_input "../kernel-plan/$tag.done"
    if ! test -s "../kernel-plan/$tag.eval"; then
      /usr/bin/time -v bash track_d/cpu.sh track_d.kernel_eval "${key%-*}" "${key#*-}" >> "../$tag-eval.log" 2>&1
    fi
  fi
done
if test "$1" = eval; then
  wait_for_kernel_input ../disjoint/joint-pilot-41.eval
  THREADS=1 /usr/bin/time -v bash track_d/cpu.sh track_d.kernel_eval report > ../kernel-summary.tmp 2>> ../kernel-summary.log
  mv ../kernel-summary.tmp ../kernel-summary.json
fi
