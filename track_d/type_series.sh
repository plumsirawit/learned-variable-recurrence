#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export THREADS=1 CORES=12-15 PYTHONDONTWRITEBYTECODE=1
case "$1" in
  fit)
    until test -s ../integrated/tree-pilot-41-2.done; do
      python3 -c 'from track_d.control import start; start()'
      sleep 90
    done
    for pair in pilot-29 large-29 large-41 pilot-41; do
      if ! test -s "../type-context/typefit-$pair.done"; then
        test "$(bash track_d/cpu.sh track_d.capacity remaining)" -gt 2200
        bash track_d/queue.sh "typefit-$pair" >> "../typefit-$pair.log" 2>&1
        test -s "../type-context/typefit-$pair.done"
      fi
    done
    if ! test -s ../type-context/likelihood.json; then
      THREADS=3 CORES=34-36 /usr/bin/time -v bash track_d/cpu.sh track_d.type_adapt likelihood >> ../type-likelihood.log 2>&1
    fi ;;
  *) exit 2 ;;
esac
