#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=19
case "$1" in
  pilot) a=5; b=5 ;;
  eight) a=6; b=8 ;;
  sixteen) a=9; b=16 ;;
  thirtytwo) a=17; b=32 ;;
  *) exit 2 ;;
esac
until test -s ../disjoint/joint-pilot-41.done && test -s ../four-report-4.json; do
  python3 -c 'from track_d.control import start; start()'
  sleep 180
done
if test "$a" -gt 5; then
  test -s "../depth-$((a-1)).json"
fi
for ((k=a;k<=b;k++)); do
  order="Distill RL"
  if ((k%2==0)); then order="RL Distill"; fi
  for kind in $order; do
    dest="../depth/$kind-draw$k/summary.json"
    if ! test -s "$dest"; then
      python3 -c 'from track_d.control import start; from track_d.cutoffs import allowance; start(); raise SystemExit(int(allowance()<600))'
      bash track_d/queue.sh "cutoff-$kind-draw$k" >> "../depth-$kind-$k.log" 2>&1
    fi
    test -s "$dest"
  done
done
/usr/bin/time -v bash track_d/cpu.sh track_d.depth_report "$b" > "../depth-$b.tmp" 2>> "../depth-$b.log"
mv "../depth-$b.tmp" "../depth-$b.json"
