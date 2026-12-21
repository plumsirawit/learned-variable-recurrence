#!/bin/bash
# Science v2 C0 after lr selection (swart, full priority): 3rd lr point per family -> seed 2 at the best lr ->
# verified-proof evaluation on the 710 dev theorems (harness v2, +auto, prefix states), each search with the GPU alone.
# Per checkpoint (4 families x 2 seeds): pass@1 (greedy chain, k=1) and 2 S3 re-expandable searches.
# R only: test-time depth r in {2, 6} (one S3 each per seed) against r_bar = 3. 32 CPU shards on swart.
set -u
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; R=/tmp/lvr-spongn/runs_m4; P2=/tmp/lvr-spongn/runs_p2
G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
fail() { date > $R/SV2_C0EVAL_FAILED; echo "$1" | mail -s "[LVR-Claude-swart] C0 eval chain FAILED" work@sirawit.space; exit 1; }
until [ -e $R/SV2_LRSEL_DONE ]; do [ -e $R/SV2_LRSEL_FAILED ] && exit 1; sleep 120; done
pool() {  # pool CONFIG NAME HOURS: train every line of CONFIG, 3 concurrent
  $G --name $2 --hours $3 -- bash -c "n=\$(wc -l < $1); for i in \$(seq 1 \$n); do while [ \$(jobs -rp | wc -l) -ge 3 ]; do sleep 20; done; S=\$(sed -n \${i}p $1); $PY scripts/train_tacgen.py \"\$S\" > $R/\$(basename $1 .jsonl)_\$i.log 2>&1 & sleep 5; done; wait"
  for n in $(python3 -c "import json;[print(json.loads(l)['name']) for l in open('$1')]"); do
    [ -e $R/$n/result.json ] || fail "training $n missing"; done
}
[ -e configs/sv2_c0_lr3.jsonl ] || $PY scripts/sv2_c0_select.py extend || fail "select extend"
pool configs/sv2_c0_lr3.jsonl sv2-c0-lr3 6
[ -e configs/sv2_c0_seed2.jsonl ] || $PY scripts/sv2_c0_select.py seed2 || fail "select seed2"
pool configs/sv2_c0_seed2.jsonl sv2-c0-seed2 6
date > $R/SV2_TRAIN_DONE
CK=$(python3 -c "import json;d=json.load(open('reports/science_v2/c0_lr_selection.json'));[print(d[f][s]) for f in ['D4','D8','R','G4'] for s in ['s1','s2']]")
# Budget guard (owner, 20 Dec 15:0x: C0 cap raised to 36 GPU-h on swart). Logged C0 GPU-h + 0.7 h unlogged
# debug/benchmark time + 1.2 h headroom for the next search must stay <= 36; otherwise stop and report.
budget_ok() { python3 -c "
import json
t = sum(d.get('gpu_h', 0) for d in map(json.loads, open('/tmp/lvr-spongn/coordination/usage.jsonl'))
        if d['name'].startswith('sv2') and d['start'] >= '2026-12-20')
print('C0 GPU-h so far', round(t + 0.7, 2)); raise SystemExit(0 if t + 0.7 + 1.2 <= 36 else 1)"; }
srch() {  # srch TAG RUN EXTRA
  [ -e $P2/dev_$1/auto_$2/DONE ] && return
  budget_ok || fail "C0 budget guard: next search $1 $2 would exceed 36 GPU-h; stopped before it"
  $G --name "sv2c0-$1-$2" --hours 2 --isolated -- env NOWAIT=1 NSH=32 STATES=prefix GUARD=true EXTRA="$3" bash scripts/p2_dev.sh $1 auto:$R/$2
  [ -e $P2/dev_$1/auto_$2/DONE ] || fail "search $1 $2"
}
# Priority order (20 Dec): pass@1 -> S3 run a -> R at r = 6 (elasticity gate iii) -> S3 run b -> R at r = 2.
RCK=$(for c in $CK; do case $c in sv2c0_R_*) echo $c;; esac; done)
for c in $CK; do srch sv2c0_p1 $c '"k": 1'; done
for c in $CK; do srch sv2c0_s3a $c '"reexpand": 2.0'; done
for c in $RCK; do srch sv2c0_r6 $c '"reexpand": 2.0, "r_test": 6'; done
for c in $CK; do srch sv2c0_s3b $c '"reexpand": 2.0'; done
for c in $RCK; do srch sv2c0_r2 $c '"reexpand": 2.0, "r_test": 2'; done
date > $R/SV2_C0EVAL_DONE
$PY scripts/sv2_c0_analysis.py > $R/c0_analysis.log 2>&1 || fail "C0 analysis script failed"
echo "C0 evaluation searches complete; analysis in reports/science_v2/c0_results.json." | mail -s "[LVR-Claude-swart] C0 evaluation searches done" work@sirawit.space
