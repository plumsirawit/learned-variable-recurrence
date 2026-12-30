#!/bin/bash
# F2 verified dev-panel search on swart (followons/F2_rename_shuffle_spec.md §4; director e949c1b0: after F4).
# Checkpoints from Zahedi, relayed by the director into $F2_INBOX/<run>/{weights.pt,vocab.json,result.json} with a
# SHA256SUMS manifest. Waits until F4 stage 2 has finished or stopped, verifies the manifest, then ONE gpucoord ticket:
# A0 = fo1_B_rinj_s{1,2}, A1 = fo2_A1_rinj_s{1,2}; Pilot 1 protocol (S3, k 8, 160 calls, 600 s, prefix, KV, seed 11, r 3).
# Log: /tmp/lvr-spongn/learnpilots/f2/f2.log
cd /home/c/spongn/Documents/learned-variable-recurrence
export XDG_RUNTIME_DIR=/run/user/9414 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/9414/bus
IN=${F2_INBOX:-/home/c/spongn/lvr_share/f2_inbox}; O=/tmp/lvr-spongn/learnpilots/f2; mkdir -p $O; chmod 700 $O
GC=/tmp/lvr-spongn/coordination/gpucoord.py; PY=/tmp/lvr-spongn/venv/bin/python; P=/tmp/lvr-spongn/mathlib_ds/p2_dev800.jsonl
log() { echo "$(date -Is) $*"; }
RUNS="fo1_B_rinj_s1 fo1_B_rinj_s2 fo2_A1_rinj_s1 fo2_A1_rinj_s2"
until grep -qE "STAGE2 DONE|STOP|ABORT" /tmp/lvr-spongn/learnpilots/f4/stage2.log 2>/dev/null; do sleep 60; done
log "F4 stage 2 finished/stopped; waiting for F2 checkpoints in $IN"
until [ -f $IN/SHA256SUMS ] && for R in $RUNS; do [ -f $IN/$R/weights.pt ] || exit 1; done; do sleep 60; done
(cd $IN && sha256sum -c SHA256SUMS) > $O/manifest_check.txt 2>&1 || { log "ABORT: manifest check failed"; cat $O/manifest_check.txt; exit 3; }
log "manifest OK; queueing f2-search"
cat > $O/wave.sh <<EOR
#!/bin/bash
for R in $RUNS; do
  C=$O/\$R; mkdir -p \$C
  cat > \$C/run.sh <<EOS
#!/bin/bash
cd /home/c/spongn/Documents/learned-variable-recurrence
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 LVR_CUDA_BLOCKING=1
for SH in 0 1 2 3 4; do
  $PY scripts/m4_search.py '{"policy": "$IN/\$R", "track": "auto", "thms": "dev_theorems.jsonl", "only": "$P", "files": 100000, "seed": 0, "shard": '\\\$SH', "nshards": 5, "k": 8, "temp": 1.0, "max_exp": 1000000, "max_calls": 160, "max_s": 600, "tac_timeout": 10, "states": "prefix", "restart_guard": true, "reexpand": 2.0, "sample_seed": 11, "goal_sep": "\\\\n", "kv": true, "log_root": true, "r_test": 3, "name": "f2_\$R", "out": "\$C"}' > \$C/shard_\\\$SH.log 2>&1 &
done
wait
EOS
  chmod +x \$C/run.sh
  systemd-run --user --wait --collect -p CPUAccounting=yes -p MemoryMax=96G --unit=lvr-f2-\$R \$C/run.sh > \$C/systemd.txt 2>&1 &
done
wait
EOR
chmod +x $O/wave.sh
python3 $GC run --agent claude --name f2-search --hours 3.5 -- $O/wave.sh
for R in $RUNS; do log "$R verified $(cat $O/$R/results_*.jsonl | grep -c '"verified": true')/$(cat $O/$R/results_*.jsonl | wc -l) tracebacks $(grep -l Traceback $O/$R/shard_*.log 2>/dev/null | wc -l)"; done
log "F2 SEARCH DONE"
