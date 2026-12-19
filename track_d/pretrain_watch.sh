#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=5 CORES=6-11
for seed in 17 29 41; do
  case "$seed" in
    17) path=../pretrain/selection.json ;;
    29|41) path=../pretrain/confirm41.done ;;
  esac
  until test -s "$path" && test -s ../capacity/panel/transitions-v1/recipe-large.json; do
    python3 -c 'from track_d.control import start; start()'
    sleep 180
  done
  /usr/bin/time -v bash track_d/cpu.sh track_d.pretrain_eval "$seed" >> "../pretrain-$seed-eval.log" 2>&1
done
