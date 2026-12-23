#!/bin/bash
# B2 dev evaluation (protocol P0.2): S3 re-expandable search, k 8, 32 expansions = matched budget, non-binding
# clock (max_s 600), seeded sampling, harness v2 prefix states, 32 shards. Usage: b2_eval.sh TAG POLICY_DIR SAMPLE_SEED
# Writes /tmp/lvr-spongn/runs_b2/eval/TAG/{results_*.jsonl,DONE|FAILED}. Runs under an outer gpucoord ticket.
cd /home/c/spongn/Documents/learned-variable-recurrence
TAG=$1; P=$2; SD=$3; PY=/tmp/lvr-spongn/venv/bin/python
O=/tmp/lvr-spongn/runs_b2/eval/$TAG; mkdir -p $O
[ -e $O/DONE ] && exit 0
NSH=${NSH:-32}
for S in $(seq 0 $((NSH - 1))); do
  $PY scripts/m4_search.py "{\"policy\": \"$P\", \"track\": \"auto\", \"thms\": \"dev_theorems.jsonl\", \"only\": \"/tmp/lvr-spongn/mathlib_ds/p2_dev800.jsonl\", \"files\": 100000, \"seed\": 0, \"shard\": $S, \"nshards\": $NSH, \"k\": 8, \"temp\": 1.0, \"max_exp\": 32, \"max_s\": 600, \"tac_timeout\": 10, \"states\": \"prefix\", \"restart_guard\": true, \"reexpand\": 2.0, \"sample_seed\": $SD, \"log_root\": true, \"name\": \"b2_$TAG\", \"out\": \"$O\"}" > $O/shard_$S.log 2>&1 &
done
wait
if grep -l Traceback $O/shard_*.log > /dev/null 2>&1; then date > $O/FAILED; else date > $O/DONE; fi
