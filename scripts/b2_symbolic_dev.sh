#!/bin/bash
# B2 P0.3: symbolic control on the 710 dev theorems (CPU only, no model): root portfolio + grind, harness v2.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; O=/tmp/lvr-spongn/runs_b2/sym_dev
export CUDA_VISIBLE_DEVICES=""
for S in $(seq 0 31); do
  $PY scripts/m4_search.py "{\"track\": \"auto\", \"thms\": \"dev_theorems.jsonl\", \"only\": \"/tmp/lvr-spongn/mathlib_ds/p2_dev800.jsonl\", \"files\": 100000, \"seed\": 0, \"shard\": $S, \"nshards\": 32, \"max_exp\": 32, \"max_s\": 300, \"tac_timeout\": 10, \"states\": \"prefix\", \"restart_guard\": true, \"extra\": [\"grind\"], \"name\": \"sym_dev\", \"out\": \"$O\"}" > $O/shard_$S.log 2>&1 &
done
wait
grep -l Traceback $O/shard_*.log > /dev/null 2>&1 && date > $O/FAILED || date > $O/DONE
