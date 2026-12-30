#!/bin/bash
# F4 stage 2 (spec §4-§6 + addendum 1), after STAGE1 DONE in /tmp/lvr-spongn/learnpilots/f4/queue.log:
#  1 fine-tunes (one ticket): V64 s1/s2 (value_frac 0.25) and control C s1/s2 (value_frac 0), from ATOM-4p s1/s2
#  2 gate G-V on V64 s1 and s2 (cal split; both must pass) -> else STOP (V64 dropped, Plum's default)
#  3 beta selection (one ticket): V64 s1 on the 200 OOD beta theorems, beta in {0.5, 1, 2}; most verified, tie -> smaller
#  4 panel search (one ticket): C (beta 0), V0 (V64, beta 0), Vbeta (V64, beta*) x seeds 1,2; Pilot 1 protocol, 710 keys
# Log: /tmp/lvr-spongn/learnpilots/f4/stage2.log ; aggregates only to git (the analysis is written by Science).
cd /home/c/spongn/Documents/learned-variable-recurrence
export XDG_RUNTIME_DIR=/run/user/9414 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/9414/bus
L=/tmp/lvr-spongn/learnpilots; F=$L/f4; GC=/tmp/lvr-spongn/coordination/gpucoord.py; PY=/tmp/lvr-spongn/venv/bin/python
log() { echo "$(date -Is) $*"; }
until grep -q "STAGE1 DONE" $F/queue.log 2>/dev/null; do sleep 60; done
log "stage 1 done; fine-tunes"
cat > $F/ft.sh <<EOR
#!/bin/bash
cd /home/c/spongn/Documents/learned-variable-recurrence
for S in 1 2; do
  for A in v64:0.25 c:0.0; do N=f4_\${A%%:*}_s\$S
    PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OMP_NUM_THREADS=2 $PY scripts/f4_v64.py train "{\"name\": \"\$N\", \"parent\": \"$L/runs/lp1_atom4p_s\$S\", \"seed\": \$S, \"steps\": 3000, \"bs\": 64, \"value_frac\": \${A##*:}, \"lr\": 0.0001, \"warmup\": 100, \"eval_every\": 1000}" > $F/\$N.log 2>&1 &
  done
  wait                       # two at a time (V64 + C of one seed): OOM margin on one L40S
done
EOR
chmod +x $F/ft.sh
python3 $GC run --agent claude --name f4-ft --hours 1.5 -- $F/ft.sh
for N in f4_v64_s1 f4_v64_s2 f4_c_s1 f4_c_s2; do [ -f $F/runs/$N/weights.pt ] || { log "ABORT: missing $N"; exit 3; }; done
log "fine-tunes done: $(for N in f4_v64_s1 f4_v64_s2 f4_c_s1 f4_c_s2; do tail -1 $F/runs/$N/log.jsonl | tr -d '\n'; echo -n ' | '; done)"
python3 $GC run --agent claude --name f4-gate --hours 0.5 -- $PY scripts/f4_v64.py gate $F/runs/f4_v64_s1 $F/runs/f4_v64_s2 > $F/gate.json 2> $F/gate.err
G=$($PY -c "import json; d=json.load(open('$F/gate.json')); print(int(d['f4_v64_s1']['gate_pass'] and d['f4_v64_s2']['gate_pass']))")
log "gate G-V: pass=$G $(tr -d '\n ' < $F/gate.json | cut -c1-900)"
[ "$G" = 1 ] || { log "GATE FAILED -> V64 dropped (spec §4); STOP"; exit 0; }
srch() {  # cell-dir policy thms only beta nshards
  O=$1; mkdir -p $O; cat > $O/run.sh <<EOR
#!/bin/bash
cd /home/c/spongn/Documents/learned-variable-recurrence
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 LVR_CUDA_BLOCKING=1
for SH in \$(seq 0 $(($6-1))); do
  $PY scripts/f4_search.py '{"policy": "$2", "track": "auto", "thms": "$3", "only": "$4", "files": 100000, "seed": 0, "shard": '\$SH', "nshards": $6, "k": 8, "temp": 1.0, "max_exp": 1000000, "max_calls": 160, "max_s": 600, "tac_timeout": 10, "states": "prefix", "restart_guard": true, "reexpand": 2.0, "sample_seed": 11, "goal_sep": "\\n", "kv": true, "log_root": true, "r_test": 3, "value_beta": $5, "name": "$(basename $O)", "out": "$O"}' > $O/shard_\$SH.log 2>&1 &
done
wait
EOR
  chmod +x $O/run.sh; echo "systemd-run --user --wait --collect -p CPUAccounting=yes -p MemoryMax=96G --unit=lvr-$(basename $O) $O/run.sh > $O/systemd.txt 2>&1 &"
}
{ echo "#!/bin/bash"; for B in 0.5 1.0 2.0; do srch $F/beta/b$B $F/runs/f4_v64_s1 dev_theorems.jsonl /home/c/spongn/lvr_share/f4/ood_beta.jsonl $B 5; done; echo wait; } > $F/beta.sh
chmod +x $F/beta.sh; mkdir -p $F/beta
python3 $GC run --agent claude --name f4-beta --hours 1.5 -- $F/beta.sh
BSEL=$($PY - <<EOP
import json, glob
v = {}
for b in ("0.5", "1.0", "2.0"):
    v[b] = sum(1 for f in glob.glob("$F/beta/b%s/results_*.jsonl" % b) for d in map(json.loads, open(f)) if d.get("verified"))
best = max(v.values()); print(min((float(b) for b in v if v[b] == best)))
EOP
)
log "beta selection: $(for B in 0.5 1.0 2.0; do echo -n "b$B $(cat $F/beta/b$B/results_*.jsonl 2>/dev/null | grep -c '"verified": true')/$(cat $F/beta/b$B/results_*.jsonl 2>/dev/null | wc -l) "; done) -> beta* = $BSEL"
P=/tmp/lvr-spongn/mathlib_ds/p2_dev800.jsonl
{ echo "#!/bin/bash"; for S in 1 2; do
    srch $F/panel/c_s$S $F/runs/f4_c_s$S dev_theorems.jsonl $P 0 5
    srch $F/panel/v0_s$S $F/runs/f4_v64_s$S dev_theorems.jsonl $P 0 5
    srch $F/panel/vb_s$S $F/runs/f4_v64_s$S dev_theorems.jsonl $P $BSEL 5
  done; echo wait; } > $F/panel.sh
chmod +x $F/panel.sh; mkdir -p $F/panel
python3 $GC run --agent claude --name f4-panel --hours 4.5 -- $F/panel.sh
log "panel done: $(for C in c_s1 c_s2 v0_s1 v0_s2 vb_s1 vb_s2; do echo -n "$C $(cat $F/panel/$C/results_*.jsonl | grep -c '"verified": true')/$(cat $F/panel/$C/results_*.jsonl | wc -l) "; done)"
log "STAGE2 DONE"
