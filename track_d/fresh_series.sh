#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=1 CORES=14-15 PYTHONDONTWRITEBYTECODE=1
await_fresh_file() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 75
  done
}
case "$1" in
  sample)
    await_fresh_file ../transfer-peak/tailfit-pilot-41.done
    test -s ../fresh/ready ;;
  verify) export CORES=16-17 ;;
  *) exit 2 ;;
esac
for pair in pilot-29 large-29 large-41 pilot-41; do
  job="fresh-$pair"
  if test "$1" = sample; then
    if ! test -s "../fresh/$job.done"; then
      test "$(bash track_d/cpu.sh track_d.capacity remaining)" -gt 330
      bash track_d/queue.sh "$job" >> "../$job.log" 2>&1
      test -s "../fresh/$job.done"
    fi
  else
    await_fresh_file "../fresh/$job.done"
    if ! test -s "../fresh/verified-$pair.json"; then
      /usr/bin/time -v bash track_d/cpu.sh track_d.fresh_verify "${pair%-*}" "${pair#*-}" >> "../$job-check.log" 2>&1
    fi
  fi
done
if test "$1" = verify; then
  /usr/bin/time -v bash track_d/cpu.sh track_d.fresh_verify combine >> ../fresh-combined.log 2>&1
fi
