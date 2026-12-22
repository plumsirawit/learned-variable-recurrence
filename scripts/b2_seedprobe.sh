#!/bin/bash
# B2 P0.1: verify that sample_seed controls sampling. Root expansion only (max_exp 1), 40 train-split files, D4 seed 1.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; O=/tmp/lvr-spongn/runs_b2/seedprobe
for run in s1a:1 s1b:1 s2:2; do
  tag=${run%%:*}; sd=${run#*:}; mkdir -p $O/$tag
  for S in 0 1 2 3; do
    $PY scripts/m4_search.py "{\"policy\": \"/tmp/lvr-spongn/runs_m4/sv2c0_D4_lr0.001_s1\", \"track\": \"auto\", \"thms\": \"train_theorems.jsonl\", \"files\": 40, \"seed\": 0, \"shard\": $S, \"nshards\": 4, \"k\": 8, \"temp\": 1.0, \"max_exp\": 1, \"max_s\": 120, \"tac_timeout\": 10, \"states\": \"prefix\", \"restart_guard\": true, \"name\": \"seedprobe_$tag\", \"out\": \"$O/$tag\", \"sample_seed\": $sd, \"log_root\": true}" > $O/$tag/shard_$S.log 2>&1 &
  done
  wait
done
