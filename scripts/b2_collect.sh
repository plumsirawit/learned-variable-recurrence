#!/bin/bash
# B2 collection search on a train-split pool: S3, k 8, 32 expansions, max_s 600, seeded, with tree dump, failure
# logging (applicability labels) and alternative closers. Usage: b2_collect.sh TAG POLICY_DIR POOL_JSONL SAMPLE_SEED [NSH]
cd /home/c/spongn/Documents/learned-variable-recurrence
TAG=$1; P=$2; POOL=$3; SD=$4; NSH=${5:-32}; PY=/tmp/lvr-spongn/venv/bin/python
O=/tmp/lvr-spongn/runs_b2/collect/$TAG; mkdir -p $O
[ -e $O/DONE ] && exit 0
for S in $(seq 0 $((NSH - 1))); do
  $PY scripts/m4_search.py "{\"policy\": \"$P\", \"track\": \"auto\", \"thms\": \"train_theorems.jsonl\", \"only\": \"$POOL\", \"files\": 100000, \"seed\": 0, \"shard\": $S, \"nshards\": $NSH, \"k\": 8, \"temp\": 1.0, \"max_exp\": ${MAXEXP:-32}, \"max_s\": 600, \"tac_timeout\": 10, \"states\": \"prefix\", \"restart_guard\": true, \"reexpand\": 2.0, \"sample_seed\": $SD, \"dump\": true, \"log_fail\": true, \"collect_closers\": true, \"name\": \"b2c_$TAG\", \"out\": \"$O\"}" > $O/shard_$S.log 2>&1 &
done
wait
if grep -l Traceback $O/shard_*.log > /dev/null 2>&1; then date > $O/FAILED; else date > $O/DONE; fi
