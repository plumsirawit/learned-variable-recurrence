#!/bin/bash
# B2 symbolic control (CPU only, no model): root portfolio + grind, harness v2. Usage: b2_symbolic.sh TAG THMS ONLY_JSONL [NSH]
cd /home/c/spongn/Documents/learned-variable-recurrence
TAG=$1; THMS=$2; ONLY=$3; NSH=${4:-16}; PY=/tmp/lvr-spongn/venv/bin/python
O=/tmp/lvr-spongn/runs_b2/sym/$TAG; mkdir -p $O; export CUDA_VISIBLE_DEVICES=""
[ -e $O/DONE ] && exit 0
for S in $(seq 0 $((NSH - 1))); do
  $PY scripts/m4_search.py "{\"track\": \"auto\", \"thms\": \"$THMS\", \"only\": \"$ONLY\", \"files\": 100000, \"seed\": 0, \"shard\": $S, \"nshards\": $NSH, \"max_exp\": 32, \"max_s\": 300, \"tac_timeout\": 10, \"states\": \"prefix\", \"restart_guard\": true, \"extra\": [\"grind\"], \"name\": \"sym_$TAG\", \"out\": \"$O\"}" > $O/shard_$S.log 2>&1 &
done
wait
if grep -l Traceback $O/shard_*.log > /dev/null 2>&1; then date > $O/FAILED; else date > $O/DONE; fi
