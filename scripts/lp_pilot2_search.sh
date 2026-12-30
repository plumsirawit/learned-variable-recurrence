#!/bin/bash
# Learning pilot 2 search wave (spec §5): CELLS="run:r ..." run concurrently on the 710-theorem dev panel with the
# Pilot 1 protocol (S3, k 8, T 1, 160 calls, 600 s, prefix states, newline join, KV, sample seed 11, 5 shards per run)
# at test-time depth r_test = r; each cell in its own systemd scope (MemoryMax 96G, CPU accounted). Call under one
# gpucoord ticket, e.g.
#   CELLS="lp2_dc_s1_r24:24 lp2_dc_s2_r24:24 lp2_c3_s1_c:3 lp2_c3_s2_c:3" python3 /tmp/lvr-spongn/coordination/gpucoord.py \
#     run --agent claude --name lp2-wave1 --hours 4 -- scripts/lp_pilot2_search.sh
export XDG_RUNTIME_DIR=/run/user/9414 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/9414/bus
L=/tmp/lvr-spongn/learnpilots; NSH=5; CELLS=${CELLS:?set CELLS="run:r ..."}
for CR in $CELLS; do
  R=${CR%%:*}; RT=${CR##*:}; C=${R}_t$RT
  P=$L/runs/$R; O=$L/search/$C; mkdir -p $O
  [ -f $P/weights.pt ] || { echo "missing $P"; exit 3; }
  cat > $O/run.sh <<EOR
#!/bin/bash
cd /home/c/spongn/Documents/learned-variable-recurrence
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 LVR_CUDA_BLOCKING=1
for SH in \$(seq 0 $((NSH-1))); do
  /tmp/lvr-spongn/venv/bin/python scripts/m4_search.py '{"policy": "$P", "track": "auto", "thms": "dev_theorems.jsonl", "only": "/tmp/lvr-spongn/mathlib_ds/p2_dev800.jsonl", "files": 100000, "seed": 0, "shard": '\$SH', "nshards": $NSH, "k": 8, "temp": 1.0, "max_exp": 1000000, "max_calls": 160, "max_s": 600, "tac_timeout": 10, "states": "prefix", "restart_guard": true, "reexpand": 2.0, "sample_seed": 11, "goal_sep": "\\n", "kv": true, "log_root": true, "r_test": $RT, "name": "$C", "out": "$O"}' > $O/shard_\$SH.log 2>&1 &
done
wait
EOR
  chmod +x $O/run.sh
  systemd-run --user --wait --collect -p CPUAccounting=yes -p MemoryMax=96G --unit=lvr-$C $O/run.sh > $O/systemd.txt 2>&1 &
done
wait
for CR in $CELLS; do R=${CR%%:*}; RT=${CR##*:}; O=$L/search/${R}_t$RT
  n=$(cat $O/results_*.jsonl 2>/dev/null | wc -l); tb=$(grep -l Traceback $O/shard_*.log 2>/dev/null | wc -l)
  echo "${R}_t$RT results $n tracebacks $tb $(grep -h 'CPU time consumed' $O/systemd.txt)"
done
