#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=16-20
wait_for_repeat_input() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 150
  done
}
case "$1" in
  sample)
    wait_for_repeat_input ../depth-16.json
    for seed in 29 41; do
      if ! test -s "../repeat-check/$seed.done"; then
        test "$(bash track_d/cpu.sh track_d.capacity remaining)" -gt $((seed==29 ? 2000 : 1050))
        bash track_d/queue.sh "repeatcheck-$seed" >> "../repeatcheck-$seed.log" 2>&1
      fi
      test -s "../repeat-check/$seed.done"
    done ;;
  verify)
    for seed in 29 41; do
      wait_for_repeat_input "../repeat-check/$seed.done"
      if ! test -s "../repeat-check/$seed.json"; then
        /usr/bin/time -v bash track_d/cpu.sh track_d.repeat_check verify "$seed" >> "../repeatcheck-$seed-eval.log" 2>&1
      fi
    done ;;
  *) exit 2 ;;
esac
