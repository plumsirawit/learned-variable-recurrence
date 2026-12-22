#!/bin/bash
# B2 main collection: re-run shards that died at start-up (CUDA OOM: 96 concurrent processes x 470 MiB > 44.5 GiB on
# 22 Dec). A shard qualifies if its log has a Traceback and it wrote no results file. Same arguments as
# b2_collect_main.sh (D4 s1, sample seed 31, 16 expansions, 32 shards per chunk), so outputs are as if never interrupted.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; M=/tmp/lvr-spongn/runs_m4/sv2c0_D4_lr0.001_s1
for j in 0 1 2; do
  O=/tmp/lvr-spongn/runs_b2/collect/main_c$j; POOL=/tmp/lvr-spongn/runs_b2/pool_main_$j.jsonl
  for S in $(seq 0 31); do
    if grep -q Traceback $O/shard_$S.log 2>/dev/null && [ ! -e $O/results_$S.jsonl ]; then
      mv $O/shard_$S.log $O/shard_$S.oom.log
      $PY scripts/m4_search.py "{\"policy\": \"$M\", \"track\": \"auto\", \"thms\": \"train_theorems.jsonl\", \"only\": \"$POOL\", \"files\": 100000, \"seed\": 0, \"shard\": $S, \"nshards\": 32, \"k\": 8, \"temp\": 1.0, \"max_exp\": 16, \"max_s\": 600, \"tac_timeout\": 10, \"states\": \"prefix\", \"restart_guard\": true, \"reexpand\": 2.0, \"sample_seed\": 31, \"dump\": true, \"log_fail\": true, \"collect_closers\": true, \"name\": \"b2c_main_c$j\", \"out\": \"$O\"}" > $O/shard_$S.log 2>&1 &
    fi
  done
done
wait
for j in 0 1 2; do O=/tmp/lvr-spongn/runs_b2/collect/main_c$j
  if grep -l Traceback $O/shard_*.log > /dev/null 2>&1; then date > $O/FAILED; else rm -f $O/FAILED; date > $O/DONE; fi
done
