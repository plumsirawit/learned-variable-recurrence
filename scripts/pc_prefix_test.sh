#!/bin/bash
# Programme C (CPU only): is a seeded S3 search at budget B an exact prefix of the same search at a larger budget?
# Runs D4 s1 on 40 train theorems at max_exp 8, 16 and 32 (CPU policy, same sample seed), dumping trees.
cd /home/c/spongn/Documents/learned-variable-recurrence
export CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2 MKL_NUM_THREADS=2; PY=/tmp/lvr-spongn/venv/bin/python; M=/tmp/lvr-spongn/runs_m4/sv2c0_D4_lr0.001_s1
for E in 8 16 32; do
  O=/tmp/lvr-spongn/runs_b2/pc_prefix/e$E; mkdir -p $O
  for S in 0 1 2 3; do
    nice -n 5 $PY scripts/m4_search.py "{\"policy\": \"$M\", \"device\": \"cpu\", \"track\": \"auto\", \"thms\": \"train_theorems.jsonl\", \"only\": \"/tmp/lvr-spongn/runs_b2/pool_prefix40.jsonl\", \"files\": 100000, \"seed\": 0, \"shard\": $S, \"nshards\": 4, \"k\": 8, \"temp\": 1.0, \"max_exp\": $E, \"max_s\": 3600, \"tac_timeout\": 10, \"states\": \"prefix\", \"restart_guard\": true, \"reexpand\": 2.0, \"sample_seed\": 41, \"dump\": true, \"log_fail\": true, \"name\": \"pcprefix_e$E\", \"out\": \"$O\"}" > $O/shard_$S.log 2>&1 &
  done
done
wait; date > /tmp/lvr-spongn/runs_b2/pc_prefix/DONE
