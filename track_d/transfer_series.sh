#!/bin/bash
set -eu
umask 077
cd /tmp/lvr-spongn/track-d/repo
export PYTHONDONTWRITEBYTECODE=1 THREADS=1 CORES=30
test -s ../pretrain/confirm41.done
if ! test -s ../transfer/transfer-tune.done; then
  bash track_d/queue.sh transfer-tune >> ../transfer-tune.log 2>&1
fi
test -s ../transfer/transfer-tune.done
confirm=$(bash track_d/cpu.sh track_d.transfer select)
if [ "$confirm" = 1 ] && ! test -s ../transfer/transfer-confirm.done; then
  bash track_d/queue.sh transfer-confirm >> ../transfer-confirm.log 2>&1
  test -s ../transfer/transfer-confirm.done
fi
