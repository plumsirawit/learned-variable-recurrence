#!/bin/bash
# Learning pilot 2 (spec reports/science_v2/programme_c/learning_pilot2_depth_spec.md): 10 training stages, one at a
# time, one gpucoord ticket per stage (training + lp_nll diagnostics at the stage boundary). Before each stage the
# remaining projection (spec §8) is checked against the 20 GPU-h cap; a stage that would exceed it does not launch
# and the chain stops.
# Run inside tmux lvr-jobs from the repo root, after lp1_all_s1/s2 exist: scripts/lp_pilot2_train.sh
set -u
cd /home/c/spongn/Documents/learned-variable-recurrence
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
PY=/tmp/lvr-spongn/venv/bin/python; L=/tmp/lvr-spongn/learnpilots; GC=/tmp/lvr-spongn/coordination/gpucoord.py
mkdir -p $L/diag
CAP=20; W1=${W1:?set W1 = projected GPU-h of search wave 1 (spec §8)}
declare -A BASE_SHA=([1]=d0f28229aea5c63035f5605959623815135e04d892829742dc532be51b2ca060 [2]=${SHA_S2:?set SHA_S2 = sha256 of lp1_all_s2/weights.pt from the Pilot 1 chain log})
C='"view":"all","bs":64,"steps":8000,"warmup":500,"lr":1e-4,"lr_const":true,"track":"auto","eval_every":4000,"goal_max":1200,"device":"cuda","vram_frac":0.9,"d":640,"h":10,"ffn":2816,"compile":true,"apps_per_mb":16,"mb_sort":4'
# stage table: name  training-seed  stage-index  rbar  inj(0/1)  init-run  projected-GPU-h (spec §8, incl. diagnostics)
STAGES="lp2_dc_s1_r6 1 1 6 1 lp1_all_s1 0.70
lp2_dc_s2_r6 2 1 6 1 lp1_all_s2 0.70
lp2_dc_s1_r12 1 2 12 1 lp2_dc_s1_r6 0.95
lp2_dc_s2_r12 2 2 12 1 lp2_dc_s2_r6 0.95
lp2_c3_s1_a 1 1 3 0 lp1_all_s1 0.40
lp2_c3_s1_b 1 2 3 0 lp2_c3_s1_a 0.40
lp2_c3_s2_a 2 1 3 0 lp1_all_s2 0.40
lp2_c3_s2_b 2 2 3 0 lp2_c3_s2_a 0.40
lp2_c3i_s1_a 1 1 3 1 lp1_all_s1 0.60
lp2_c3i_s1_b 1 2 3 1 lp2_c3i_s1_a 0.60"
used() { python3 -c "
import json; print(round(sum(json.loads(l)['gpu_h'] for l in open('/tmp/lvr-spongn/coordination/usage.jsonl') if json.loads(l)['name'].startswith(('lp2_', 'lp-tput-p2', 'lp-probe-p2'))), 4))"; }
for N in lp1_all_s1 lp1_all_s2; do [ -f $L/runs/$N/weights.pt ] || { echo "ABORT: base $N missing"; exit 3; }; done
for S in 1 2; do
  echo "${BASE_SHA[$S]}  $L/runs/lp1_all_s$S/weights.pt" | sha256sum --check --quiet || { echo "ABORT: base lp1_all_s$S hash mismatch"; exit 3; }
done
mapfile -t ROWS <<< "$STAGES"; STOPPED=" "
for i in "${!ROWS[@]}"; do
  read -r N SD SI RB INJ INIT H <<< "${ROWS[$i]}"; ARM=${N%_*}
  case "$STOPPED" in *" $ARM "*) echo "skip $N (arm $ARM stopped)"; continue;; esac
  if [ -f $L/runs/$N/weights.pt ] && [ -f $L/runs/$N/result.json ] && [ -f $L/diag/$N.json ]; then echo "skip $N (done)"; continue; fi
  REM=$(for j in "${!ROWS[@]}"; do [ $j -ge $i ] && echo "${ROWS[$j]}" | awk '{print $7}'; done | paste -sd+ | bc)
  U=$(used)
  python3 -c "import sys; sys.exit(0 if $U + $REM + $W1 <= $CAP else 1)" || {
    echo "$(date -Is) CAP STOP before $N: used $U + remaining training $REM + wave 1 $W1 > $CAP"; exit 4; }
  [ -f $L/runs/$INIT/weights.pt ] || { echo "$(date -Is) ABORT: init $INIT missing"; exit 3; }
  X=""; [ $INJ = 1 ] && X=',"lp_inj":true,"lp_K":8'
  SPEC="{\"name\":\"$N\",\"seed\":$((100 * SD + SI)),$C,\"loop\":{\"pre\":1,\"core\":2,\"coda\":1,\"r\":$RB,\"ln\":true},\"init\":\"$L/runs/$INIT\"$X}"
  AG=$(printf '%s\n' 3 $RB $((2 * RB)) | sort -nu | paste -sd,)
  echo "$(date -Is) start $N (used $U, remaining $REM, wave 1 $W1)"
  if [ "${DRY:-0}" = 1 ]; then echo "DRY spec $SPEC agree $AG hours $(python3 -c "print(round(2 * $H + 0.5, 2))")"; continue; fi
  python3 $GC run --agent claude --name $N --hours $(python3 -c "print(round(2 * $H + 0.5, 2))") -- bash -c \
    "$PY scripts/lp_train.py '$SPEC' > $L/$N.log 2>&1 && $PY scripts/lp_nll.py $L/runs/$N 1,2,3,6,12,24,48 --resid 48 --agree $AG > $L/diag/$N.json 2> $L/diag/$N.err"
  [ -f $L/runs/$N/weights.pt ] && [ -f $L/runs/$N/result.json ] && [ -s $L/diag/$N.json ] || { echo "$(date -Is) ABORT: $N has no outputs"; exit 3; }
  python3 -c "
import json, math, sys
log = [json.loads(l) for l in open('$L/runs/$N/log.jsonl')]
base = [json.loads(l) for l in open('$L/runs/lp1_all_s$SD/log.jsonl')][-1]['dev_nll_char']
d = json.load(open('$L/diag/$N.json')); rs = d['resid']
bad = [k for k, ok in (('non-finite loss', all(math.isfinite(x['loss']) for x in log)),
                       ('dev NLL > 2x base final', all(x['dev_nll_char'] <= 2 * base for x in log)),
                       ('residual grows to rbar', $INJ == 0 or $RB <= 3 or rs[$RB - 1] <= rs[1])) if not ok]
print('divergence checks:', bad or 'pass', '| resid it2 %.4f it%d %.4f' % (rs[1], $RB, rs[$RB - 1]))
sys.exit(1 if bad else 0)" || { echo "$(date -Is) STOP: $N divergence rule (spec §7); arm $ARM stops at this boundary"; STOPPED="$STOPPED$ARM "; continue; }
  sha256sum $L/runs/$N/weights.pt
  echo "$(date -Is) done $N; pilot-2 GPU-h so far $(used)"
done
echo "$(date -Is) ALL STAGES DONE"
