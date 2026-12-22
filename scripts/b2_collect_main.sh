#!/bin/bash
# B2 main collection: 3 chunks concurrently (96 shards), D4 seed 1, sample seed 31, 16 expansions.
cd /home/c/spongn/Documents/learned-variable-recurrence
M=/tmp/lvr-spongn/runs_m4/sv2c0_D4_lr0.001_s1
for j in 0 1 2; do MAXEXP=16 bash scripts/b2_collect.sh main_c$j $M /tmp/lvr-spongn/runs_b2/pool_main_$j.jsonl 31 32 & done
wait
