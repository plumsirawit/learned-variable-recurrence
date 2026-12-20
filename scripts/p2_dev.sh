#!/bin/bash
# P2 dev searches (reports/prover/p2_protocol.md): one policy at a time (search isolation; GPU otherwise idle),
# 16 shards over the fixed 800 dev theorems, frozen M4 v1 settings. Usage: p2_dev.sh TAG TRACK:POLICY_DIR ...
# Waits until no train_tacgen.py process of mine is running. Writes <out>/DONE per policy and ALL_DONE at the end.
set -u
TAG=$1; shift
cd "$(dirname "$0")/.."
# Under the shared GPU lock (lvr/gpucoord.py, 19 Dec) isolation comes from the lock; NOWAIT=1 skips the legacy wait
# (another agent's CPU process with the same script name must not stall a lock holder).
[ -n "${NOWAIT:-}" ] || while pgrep -u "$(id -un)" -f "[t]rain_tacgen.py" > /dev/null; do sleep 60; done
OUTR=/tmp/lvr-spongn/runs_p2/dev_$TAG; mkdir -p $OUTR
for TP in "$@"; do
  TR=${TP%%:*}; P=${TP#*:}
  [ -n "$P" ] && [ -e "$P/result.json" ] || { echo "p2_dev: no policy run at '$P', skipped" >&2; continue; }
  N=$(basename $P); OUT=$OUTR/${TR}_$N
  [ -e $OUT/DONE ] && continue
  mkdir -p $OUT
  NSH=${NSH:-16}
  for S in $(seq 0 $((NSH - 1))); do
    SPEC="{\"policy\": \"$P\", \"track\": \"$TR\", \"thms\": \"dev_theorems.jsonl\", \"only\": \"/tmp/lvr-spongn/mathlib_ds/p2_dev800.jsonl\", \"files\": 100000, \"seed\": 0, \"shard\": $S, \"nshards\": $NSH, \"k\": 8, \"temp\": 1.0, \"max_exp\": 32, \"max_s\": 120, \"tac_timeout\": 10, \"states\": \"${STATES:-v1}\", \"restart_guard\": ${GUARD:-true}, \"name\": \"dev_$N\", \"out\": \"$OUT\"${EXTRA:+, $EXTRA}}"
    /tmp/lvr-spongn/venv/bin/python scripts/m4_search.py "$SPEC" > $OUT/shard_$S.log 2>&1 &
  done
  wait
  if grep -l Traceback $OUT/shard_*.log > /dev/null 2>&1; then date > $OUT/FAILED; else date > $OUT/DONE; fi
done
date > $OUTR/ALL_DONE
