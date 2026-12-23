#!/bin/bash
# B2 Phase I dev evaluation (prereg §4 + amendment 1): 9 arms x 2 training seeds x sample seeds {11,12} at the selected
# lr, in the frozen arm order; 3 evaluations per gpucoord ticket (20 shards each: 81 processes OOMed on 23 Dec), dead shards repaired via b2_eval_r.sh. Before every ticket: guard that
# B2 cumulative GPU-h + 1.6 <= 35.90 (amendment 1 hard stop). Writes eval/PHASE1_EVAL_DONE or _STOPPED or _FAILED.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; FT=/tmp/lvr-spongn/runs_b2/ft; EV=/tmp/lvr-spongn/runs_b2/eval
CH=/tmp/lvr-spongn/runs_b2/sel2/choice.json
G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
mail_() { echo "$2" | mail -s "[LVR-Claude-swart] $1" work@sirawit.space; }
rm -f $EV/PHASE1_EVAL_FAILED
[ -e $CH ] || { date > $EV/PHASE1_EVAL_FAILED; mail_ "B2 Phase I eval FAILED" "no selection choice"; exit 1; }
used() { python3 -c "
import json; print(round(sum(d.get('gpu_h',0) for d in map(json.loads, open('/tmp/lvr-spongn/coordination/usage.jsonl')) if d['agent']=='claude' and d['name'].startswith('b2-')),3))"; }
JOBS=()
for a in A Ax Bsamp Bset C Cnosym E Dtraj Dmin; do
  lr=$(python3 -c "import json;print(json.load(open('$CH'))['$a']['lr'])")
  for s in 1 2; do for sd in 11 12; do JOBS+=("p1_${a}_s${s}_sd${sd} $FT/p1_${a}_s${s}_lr${lr} $sd"); done; done
done
i=0; n=${#JOBS[@]}
while [ $i -lt $n ]; do
  batch=("${JOBS[@]:$i:3}"); i=$((i + 3))
  todo=(); for j in "${batch[@]}"; do set -- $j; [ -e $EV/$1/DONE ] || todo+=("$j"); done
  [ ${#todo[@]} = 0 ] && continue
  u=$(used); python3 -c "raise SystemExit(0 if $u + 1.6 <= 35.90 else 1)" || {
    date > $EV/PHASE1_EVAL_STOPPED; mail_ "B2 Phase I eval STOPPED at hard stop" "B2 used $u GPU-h; next batch would pass 35.90. Completed: $(ls $EV | grep -c p1_)"; exit 0; }
  printf '%s\n' "${todo[@]}" > $EV/batch_now.txt
  $G --name "b2-phase1-eval" --hours 2.5 -- bash -c 'while read t p s; do NSH=20 OMP_NUM_THREADS=1 bash scripts/b2_eval_r.sh $t $p $s & done < '"$EV"'/batch_now.txt; wait'
  for j in "${todo[@]}"; do set -- $j; [ -e $EV/$1/DONE ] || { date > $EV/PHASE1_EVAL_FAILED; mail_ "B2 Phase I eval FAILED" "$1 did not finish"; exit 1; }; done
done
date > $EV/PHASE1_EVAL_DONE
