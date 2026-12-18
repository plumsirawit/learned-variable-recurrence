#!/bin/bash
# Harness v2 pilot (track C, 18 Dec): portfolio+grind on the fixed 800 dev theorems with v1 (allTactics) start
# states vs v2 (file-prefix environment) start states. CPU only; 8 shards per arm, both arms in parallel.
set -u
cd "$(dirname "$0")/.."
OUTR=/tmp/lvr-spongn/runs_hv2; mkdir -p $OUTR
for ST in v1 prefix; do
  OUT=$OUTR/port_$ST; mkdir -p $OUT
  for S in $(seq 0 7); do
    SPEC="{\"track\": \"full\", \"extra\": [\"grind\"], \"states\": \"$ST\", \"thms\": \"dev_theorems.jsonl\", \"only\": \"/tmp/lvr-spongn/mathlib_ds/p2_dev800.jsonl\", \"files\": 100000, \"seed\": 0, \"shard\": $S, \"nshards\": 8, \"k\": 8, \"temp\": 1.0, \"max_exp\": 32, \"max_s\": 120, \"tac_timeout\": 10, \"name\": \"hv2_$ST\", \"out\": \"$OUT\"}"
    CUDA_VISIBLE_DEVICES="" /tmp/lvr-spongn/venv/bin/python scripts/m4_search.py "$SPEC" > $OUT/shard_$S.log 2>&1 &
  done
done
wait
date > $OUTR/DONE
