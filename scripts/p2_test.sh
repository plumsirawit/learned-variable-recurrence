#!/bin/bash
# P2 LOCKED TEST searches (reports/prover/p2_protocol.md): one policy at a time (search isolation; GPU otherwise idle),
# 16 shards over all 4,680 M4 test theorems, frozen M4 v1 settings. Usage: p2_test.sh TAG TRACK:POLICY_DIR ...
# Waits until no train_tacgen.py process of mine is running. Writes <out>/DONE per policy and ALL_DONE at the end.
set -u
TAG=$1; shift
cd "$(dirname "$0")/.."
while pgrep -u "$(id -un)" -f "[t]rain_tacgen.py" > /dev/null; do sleep 60; done
OUTR=/tmp/lvr-spongn/runs_p2/test_$TAG; mkdir -p $OUTR
for TP in "$@"; do
  TR=${TP%%:*}; P=${TP#*:}; N=$(basename $P); OUT=$OUTR/${TR}_$N
  [ -e $OUT/DONE ] && continue
  mkdir -p $OUT
  for S in $(seq 0 15); do
    SPEC="{\"policy\": \"$P\", \"track\": \"$TR\", \"files\": 100000, \"seed\": 0, \"shard\": $S, \"nshards\": 16, \"k\": 8, \"temp\": 1.0, \"max_exp\": 32, \"max_s\": 120, \"tac_timeout\": 10, \"name\": \"test_$N\", \"out\": \"$OUT\"}"
    /tmp/lvr-spongn/venv/bin/python scripts/m4_search.py "$SPEC" > $OUT/shard_$S.log 2>&1 &
  done
  wait
  date > $OUT/DONE
done
date > $OUTR/ALL_DONE
