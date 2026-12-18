#!/bin/bash
# P2 pool search for one EI round (reports/prover/p2_protocol.md). Usage:
#   p2_round.sh ROUND ATOMIC_POLICY_DIR AUTO_POLICY_DIR [WAIT_FOR_FILE]
# Env LOG_FAIL=true also records failed tactic attempts + Lean messages in the tree dump (instrumentation only;
# search behaviour unchanged; on from round 2 for track C data).
# Waits for WAIT_FOR_FILE (e.g. the last Q2 run's result.json), then runs 8 shards per track at the frozen
# M4 v1 settings on the 20k train pool, tree dump on. Writes DONE in the round dir when all shards exit.
set -u
R=$1; PA=$2; PU=$3; W=${4:-}; LF=${LOG_FAIL:-false}
cd "$(dirname "$0")/.."
OUT=/tmp/lvr-spongn/runs_p2/round$R; mkdir -p $OUT
if [ -n "$W" ]; then while [ ! -e "$W" ]; do sleep 60; done; fi
date > $OUT/START
for TR in atomic auto; do
  if [ $TR = atomic ]; then P=$PA; else P=$PU; fi
  for S in 0 1 2 3 4 5 6 7; do
    SPEC="{\"policy\": \"$P\", \"track\": \"$TR\", \"thms\": \"train_theorems.jsonl\", \"only\": \"/tmp/lvr-spongn/mathlib_ds/p2_pool.jsonl\", \"files\": 100000, \"seed\": 0, \"shard\": $S, \"nshards\": 8, \"k\": 8, \"temp\": 1.0, \"max_exp\": 32, \"max_s\": 120, \"tac_timeout\": 10, \"dump\": true, \"log_fail\": $LF, \"name\": \"p2_r${R}_$TR\", \"out\": \"$OUT/$TR\"}"
    /tmp/lvr-spongn/venv/bin/python scripts/m4_search.py "$SPEC" > $OUT/${TR}_$S.log 2>&1 &
  done
done
wait
date > $OUT/DONE
