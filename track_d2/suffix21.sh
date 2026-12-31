#!/usr/bin/env bash
# 256 deterministic training-parent alternatives only, under the prior queue cutoff.
set -euo pipefail
umask 077
test "$(hostname -s)" = zahedi
test "$(git branch --show-current)" = track-d2-zahedi
D=/tmp/spongn/d2
export PATH="$D/env/bin:$D/lean-4.37.0-rc2-linux/bin:$PATH"
test -f "$D/queue21/audit/receipt.json"
test ! -e "$D/queue21/suffix/receipt.json"
test ! -e "$D/queue21/STOP"
limit=$((1797889200-$(date +%s)-6))
test "$limit" -gt 10
test "$limit" -le 1850
awk -F '\t' -v cap="$limit" '{cpu+=$4} END {exit (cpu+4*(cap+6)>=360000)}' reports/track_d2/ledger.tsv
systemd-run --user --collect --unit=lvr-d2-suffix-21 --working-directory="$PWD" \
  --property=RuntimeMaxSec="$limit" --property=TimeoutStopSec=5 \
  --property=KillMode=control-group --property=MemoryMax=24G \
  --property=TasksMax=2048 --property=Nice=10 --property=UMask=0077 \
  --setenv=CUDA_VISIBLE_DEVICES= --setenv=OPENBLAS_NUM_THREADS=1 \
  --setenv=OMP_NUM_THREADS=1 --setenv=RAYON_NUM_THREADS=1 \
  --setenv=PATH="$PATH" /usr/bin/taskset -c 0-3 "$D/env/bin/python" -m track_d2.suffix21 run
