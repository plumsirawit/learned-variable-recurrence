#!/bin/bash
# Batched-decoding study on swart (director 1da57b6; design frozen in reports/science_v2/batched_decode_validation.md).
# Stages (each one gpucoord ticket):   bench | parity | thru     usage: scripts/bdec_gpu.sh STAGE   (wraps in gpucoord)
# Inputs: B2 5M D4 s1 checkpoint + sel_panel2 only (no Programme C checkpoints, no benchmark data).
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; O=/tmp/lvr-spongn/bdec; mkdir -p $O
P=/tmp/lvr-spongn/runs_m4/sv2c0_D4_lr0.001_s1; PANEL=/tmp/lvr-spongn/runs_b2/extract_main/sel_panel2.jsonl
STAGE=$1
declare -A HOURS=([bench]=0.5 [parity]=3.0 [thru]=2.6 [rethru]=0.5)
if [ "$2" != inner ]; then
  exec $PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD --name bdec-$STAGE --hours ${HOURS[$STAGE]} -- bash scripts/bdec_gpu.sh $STAGE inner
fi
spec() {  # $1 out  $2 shard  $3 nshards  $4 sample_seed  $5 extra json fields
  echo "{\"policy\": \"$P\", \"track\": \"auto\", \"thms\": \"train_theorems.jsonl\", \"only\": \"$PANEL\", \"files\": 100000, \"seed\": 0, \"shard\": $2, \"nshards\": $3, \"k\": 8, \"temp\": 1.0, \"max_exp\": 32, \"max_s\": 1800, \"tac_timeout\": 10, \"states\": \"prefix\", \"restart_guard\": true, \"reexpand\": 2.0, \"sample_seed\": $4, \"log_root\": true, \"name\": \"bdec\", \"out\": \"$1\"$5}"
}
start_server() {  # $1 rows  $2 socket  $3 log  [$4 --graphs]
  rm -f $2; $PY scripts/batched_decode.py serve $P $2 --rows $1 --device cuda $4 > $3 2>&1 &
  SRV=$!; for i in $(seq 120); do [ -S $2 ] && break; sleep 1; done
}
stop_server() { kill $SRV 2>/dev/null; wait $SRV 2>/dev/null; }

if [ $STAGE = bench ]; then
  $PY scripts/batched_decode.py bench $P --device cuda --secs 45 --reps 1,4,16,64 > $O/bench_nographs.jsonl 2> $O/bench_nographs.err
  $PY scripts/batched_decode.py bench $P --device cuda --secs 45 --reps 1,4,16,64 --graphs > $O/bench_graphs.jsonl 2> $O/bench_graphs.err
  date > $O/BENCH_DONE
fi

if [ $STAGE = parity ]; then
  # P1: batched server (128 rows) + 16 clients, full panel, seeds 51 and 52 (reference = 24 Dec kv-off runs)
  for sd in 51 52; do
    D=$O/p1_b16_sd$sd; mkdir -p $D; start_server 128 $O/p1.sock $D/server.log
    for S in $(seq 0 15); do
      CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=1 $PY scripts/m4_search.py "$(spec $D $S 16 $sd ", \"device\": \"cpu\", \"batched\": \"$O/p1.sock\"")" > $D/shard_$S.log 2>&1 &
    done
    wait $(jobs -p | grep -v "^$SRV$"); stop_server
  done
  # P2: same server config, ONE client, seed 51, shards 0 and 1 of 16 (vs the same shards of p1_b16_sd51)
  D=$O/p2_b1_sd51; mkdir -p $D; start_server 128 $O/p2.sock $D/server.log
  for S in 0 1; do
    CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=1 $PY scripts/m4_search.py "$(spec $D $S 16 51 ", \"device\": \"cpu\", \"batched\": \"$O/p2.sock\"")" > $D/shard_$S.log 2>&1
  done
  stop_server
  date > $O/PARITY_DONE
fi

# rethru (28 Dec 22:55): re-run single thru windows into *_rerun dirs, e.g. RETHRU="batg:16" (the original batg N16
# window overlapped a memory-heavy CPU job and the 22:40 OOM); originals are kept untouched.
if [ $STAGE = rethru ]; then
  STAGE=thru; ONLY="${RETHRU:-batg:16}"; TAG=_rerun
fi
if [ $STAGE = thru ]; then
  # Throughput: fixed 15-min windows; N processes each own files[i::N]; count completed searches in the window.
  W=900
  for N in 1 4 16; do
    for arm in ref bat batg; do   # batg: batched + CUDA graphs (amendment 28 Dec 20:01, before any throughput result)
      if [ -n "$ONLY" ] && ! [[ " $ONLY " == *" $arm:$N "* ]]; then continue; fi
      D=$O/thru_${arm}_N$N$TAG; rm -rf $D; mkdir -p $D
      [ $arm = bat ] && start_server $((8 * N)) $O/thru.sock $D/server.log
      [ $arm = batg ] && start_server $((8 * N)) $O/thru.sock $D/server.log --graphs
      PIDS=""
      for S in $(seq 0 $((N - 1))); do
        if [ $arm = ref ]; then
          OMP_NUM_THREADS=1 setsid $PY scripts/m4_search.py "$(spec $D $S $N 51 "")" > $D/shard_$S.log 2>&1 &
        else
          CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=1 setsid $PY scripts/m4_search.py "$(spec $D $S $N 51 ", \"device\": \"cpu\", \"batched\": \"$O/thru.sock\"")" > $D/shard_$S.log 2>&1 &
        fi
        PIDS="$PIDS $!"
      done
      date +%s > $D/t_start; sleep $W; date +%s > $D/t_stop
      cat $D/results_*.jsonl 2>/dev/null | wc -l > $D/n_done
      nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader > $D/gpu_at_stop
      for p in $PIDS; do kill -- -$p 2>/dev/null; done; sleep 3; for p in $PIDS; do kill -9 -- -$p 2>/dev/null; done   # setsid: own process group incl. Lean REPLs
      [ $arm != ref ] && stop_server
      sleep 5
    done
  done
  date > $O/THRU${TAG}_DONE
fi
