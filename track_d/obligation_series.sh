#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=1 CORES=10-11 PYTHONDONTWRITEBYTECODE=1
await_obligation_file() {
  until test -s "$1"; do
    python3 -c 'from track_d.control import start; start()'
    sleep 90
  done
}
case "$1" in
  fit) await_obligation_file ../type-context/typefit-pilot-41.done ;;
  eval) export THREADS=5 CORES=0-5 ;;
  *) exit 2 ;;
esac
for pair in pilot-29 large-29 large-41 pilot-41; do
  tag="obligation-$pair"
  if test "$1" = fit; then
    if ! test -s "../obligations/$tag.done"; then
      test "$(bash track_d/cpu.sh track_d.capacity remaining)" -gt 1400
      bash track_d/queue.sh "$tag" >> "../$tag.log" 2>&1
    fi
    test -s "../obligations/$tag.done"
  else
    await_obligation_file "../obligations/$tag.done"
    if ! test -s "../obligations/$tag.eval"; then
      /usr/bin/time -v bash track_d/cpu.sh track_d.obligation_eval "${pair%-*}" "${pair#*-}" >> "../$tag-eval.log" 2>&1
    fi
  fi
done
if test "$1" = eval; then
  THREADS=1 /usr/bin/time -v bash track_d/cpu.sh track_d.obligation_eval report >> ../obligation-summary.log 2>&1
fi
