#!/bin/bash
# KV-cached decoding: GPU bf16 parity check (prerequisite for using "kv": true in NEW experiments, e.g. B2 Phase II).
# D4 s1 base on sel_panel2 (200 train-split theorems, outside all collection pools; no dev/test data), S3 k 8,
# 32 expansions, sample seeds 51 and 52, kv off vs on: 4 runs x 10 shards in ONE gpucoord ticket (b2-kvparity).
# Frozen parity criterion (kv_decode_validation.md, 24 Dec): |mean solve delta (on - off)| <= 4 of 200 AND
# greedy root candidate (row 0) identical on >= 90% of theorems. Speed is reported.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; O=/tmp/lvr-spongn/runs_b2/kvpar; mkdir -p $O
PANEL=/tmp/lvr-spongn/runs_b2/extract_main/sel_panel2.jsonl; P=/tmp/lvr-spongn/runs_m4/sv2c0_D4_lr0.001_s1
if [ "$1" != inner ]; then
  $PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD --name b2-kvparity --hours 1.5 -- bash scripts/kv_gpu_parity.sh inner
  exit 0
fi
for kv in false true; do for sd in 51 52; do
  D=$O/kv${kv}_sd$sd; mkdir -p $D
  for S in $(seq 0 9); do
    OMP_NUM_THREADS=1 $PY scripts/m4_search.py "{\"policy\": \"$P\", \"kv\": $kv, \"track\": \"auto\", \"thms\": \"train_theorems.jsonl\", \"only\": \"$PANEL\", \"files\": 100000, \"seed\": 0, \"shard\": $S, \"nshards\": 10, \"k\": 8, \"temp\": 1.0, \"max_exp\": 32, \"max_s\": 1800, \"tac_timeout\": 10, \"states\": \"prefix\", \"restart_guard\": true, \"reexpand\": 2.0, \"sample_seed\": $sd, \"log_root\": true, \"name\": \"kvpar\", \"out\": \"$D\"}" > $D/shard_$S.log 2>&1 &
  done
done; done
wait
date > $O/DONE
