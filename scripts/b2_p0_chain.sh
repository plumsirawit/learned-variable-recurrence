#!/bin/bash
# B2 P0.2 + P0.4 under one GPU ticket: 3 waves of 2 concurrent jobs (64 shards on 128 cores).
cd /home/c/spongn/Documents/learned-variable-recurrence
M=/tmp/lvr-spongn/runs_m4; POOL=/tmp/lvr-spongn/runs_b2/pool_pilot.jsonl; L=/tmp/lvr-spongn/runs_b2/p0_waves.log
wave() { echo "$(date -Iseconds) start $*" >> $L; }
wave "1: eval D4s1 sd11 + collect pilot sd21"
bash scripts/b2_eval.sh A0_D4s1_sd11 $M/sv2c0_D4_lr0.001_s1 11 & bash scripts/b2_collect.sh pilot_D4s1_sd21 $M/sv2c0_D4_lr0.001_s1 $POOL 21 & wait
wave "2: eval D4s2 sd11 + collect pilot sd22"
bash scripts/b2_eval.sh A0_D4s2_sd11 $M/sv2c0_D4_lr0.001_s2 11 & bash scripts/b2_collect.sh pilot_D4s1_sd22 $M/sv2c0_D4_lr0.001_s1 $POOL 22 & wait
wave "3: eval D4s1 sd12 + D4s2 sd12"
bash scripts/b2_eval.sh A0_D4s1_sd12 $M/sv2c0_D4_lr0.001_s1 12 & bash scripts/b2_eval.sh A0_D4s2_sd12 $M/sv2c0_D4_lr0.001_s2 12 & wait
echo "$(date -Iseconds) end" >> $L
