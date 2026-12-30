#!/bin/bash
# F4 (V64) label searches (followons/F4_v64_value_pilot_spec.md §3, addendum 1): Pilot 1 protocol (S3, k 8, T 1,
# 160 calls, 600 s, prefix states, newline join, KV, sample seed 11, r_test 3) with tree dumps, on the private target
# lists from scripts/f4_targets.py. log_fail (director Addendum 6 §3(4)): failed attempts archived in the dump only; no search/result change. Cells c0,c1,c4 -> parent ATOM-4p s1; c2,c3,c5 -> s2. Each cell in its own
# systemd scope (MemoryMax 96G; Pilot 1 peak about 7.5 GB per shard). Call under ONE gpucoord ticket:
#   python3 /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --name f4-labels --hours 5 -- scripts/f4_labels.sh
export XDG_RUNTIME_DIR=/run/user/9414 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/9414/bus
L=/tmp/lvr-spongn/learnpilots; T=/home/c/spongn/lvr_share/f4; OUTR=$L/f4/labels
CELLS=${CELLS:-"c0:lp1_atom4p_s1:train:7 c1:lp1_atom4p_s1:train:7 c2:lp1_atom4p_s2:train:7 c3:lp1_atom4p_s2:train:7 c4:lp1_atom4p_s1:ood:2 c5:lp1_atom4p_s2:ood:2"}
for CR in $CELLS; do
  IFS=: read -r C RUN KIND NSH <<< "$CR"
  P=$L/runs/$RUN; O=$OUTR/$C; mkdir -p $O; chmod 700 $OUTR $O
  [ -f $P/weights.pt ] || { echo "missing $P"; exit 3; }
  if [ $KIND = train ]; then TH=train_theorems.jsonl; ONLY=$T/train_$C.jsonl; else TH=dev_theorems.jsonl; ONLY=$T/ood_$C.jsonl; fi
  [ -f $ONLY ] || { echo "missing $ONLY"; exit 3; }
  cat > $O/run.sh <<EOR
#!/bin/bash
cd /home/c/spongn/Documents/learned-variable-recurrence
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 LVR_CUDA_BLOCKING=1
for SH in \$(seq 0 $((NSH-1))); do
  /tmp/lvr-spongn/venv/bin/python scripts/m4_search.py '{"policy": "$P", "track": "auto", "thms": "$TH", "only": "$ONLY", "files": 100000, "seed": 0, "shard": '\$SH', "nshards": $NSH, "k": 8, "temp": 1.0, "max_exp": 1000000, "max_calls": 160, "max_s": 600, "tac_timeout": 10, "states": "prefix", "restart_guard": true, "reexpand": 2.0, "sample_seed": 11, "goal_sep": "\\n", "kv": true, "log_root": true, "r_test": 3, "dump": true, "log_fail": true, "name": "f4_$C", "out": "$O"}' > $O/shard_\$SH.log 2>&1 &
done
wait
EOR
  chmod +x $O/run.sh
  systemd-run --user --wait --collect -p CPUAccounting=yes -p MemoryMax=96G --unit=lvr-f4-$C $O/run.sh > $O/systemd.txt 2>&1 &
done
wait
for CR in $CELLS; do IFS=: read -r C RUN KIND NSH <<< "$CR"; O=$OUTR/$C
  n=$(cat $O/results_*.jsonl 2>/dev/null | wc -l); tb=$(grep -l Traceback $O/shard_*.log 2>/dev/null | wc -l)
  echo "f4_$C results $n tracebacks $tb $(grep -h 'CPU time consumed\|Memory peak' $O/systemd.txt | tr '\n' ' ')"
done
