#!/bin/bash
# Programme D 5M pilot (reports/science_v2/programme_d/pilot_prereg.md): train MOM and INJ (seeds 1, 2), then the
# depth sweep on 6 checkpoints (RLN s1/s2 reused). Tickets pd-*; hard stop pd-* <= 14 GPU-h.
# Writes /tmp/lvr-spongn/runs_pd/PD_TRAIN_DONE | PD_FAILED | PD_STOPPED. Search is a separate step after G-D1.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; M=/tmp/lvr-spongn/runs_m4; R=/tmp/lvr-spongn/runs_pd; mkdir -p $R
G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
fail() { date > $R/PD_FAILED; echo "$1" | mail -s "[LVR-Claude-swart] Programme D pilot FAILED" work@sirawit.space; exit 1; }
guard() { python3 -c "
import json; t=sum(d.get('gpu_h',0) for d in map(json.loads, open('/tmp/lvr-spongn/coordination/usage.jsonl')) if d['agent']=='claude' and d['name'].startswith('pd-'))
raise SystemExit(0 if t + $1 <= 14.0 else 1)" || { date > $R/PD_STOPPED; echo "pd at hard stop" | mail -s "[LVR-Claude-swart] Programme D STOPPED" work@sirawit.space; exit 0; }; }
spec() { echo "{\"seed\": $2, \"track\": \"auto\", \"steps\": 30000, \"bs\": 64, \"warmup\": 1000, \"eval_every\": 5000, \"goal_max\": 1200, \"device\": \"cuda\", \"threads\": 2, \"vram_frac\": 0.45, \"loop\": {\"pre\": 1, \"core\": 2, \"coda\": 1, \"r\": 3, \"ln\": true}, \"pd\": \"$1\", \"lr\": 0.001, \"name\": \"pd_$1_s$2\", \"compile\": true}"; }
for s in 1 2; do
  todo=""; for a in mom inj; do [ -e $M/pd_${a}_s$s/weights.pt ] || todo="$todo $a"; done
  [ -z "$todo" ] && continue
  guard 3.5
  for a in $todo; do spec $a $s; done > $R/train_s$s.txt
  $G --name pd-train-s$s --hours 3.5 -- bash -c "cd $PWD; while read -r S; do n=\$(echo \"\$S\" | sed -E 's/.*\"name\": \"([^\"]+)\".*/\\1/'); PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OMP_NUM_THREADS=2 $PY scripts/pd_tacgen.py train \"\$S\" > $R/\$n.log 2>&1 & done < $R/train_s$s.txt; wait"
  for a in mom inj; do [ -e $M/pd_${a}_s$s/weights.pt ] || fail "train pd_${a}_s$s"; done
done
RUNS="rln_s1_R_ln_lr0.001_s1 rln_s1_R_ln_lr0.001_s2 pd_mom_s1 pd_mom_s2 pd_inj_s1 pd_inj_s2"
todo=""; for r in $RUNS; do [ -e $R/depth_$r.json ] || todo="$todo $r"; done
if [ -n "$todo" ]; then
  guard 1.0
  $G --name pd-sweep --hours 1.5 -- bash -c "cd $PWD; for r in $todo; do OMP_NUM_THREADS=2 $PY scripts/pd_depth.py $M/\$r $R/depth_\$r.json --device cuda > $R/depth_\$r.log 2>&1 & done; wait"
  for r in $RUNS; do [ -e $R/depth_$r.json ] || fail "sweep $r"; done
fi
date > $R/PD_TRAIN_DONE
echo "Programme D pilot: training + depth sweep done; G-D1 analysis next" | mail -s "[LVR-Claude-swart] Programme D pilot training done" work@sirawit.space
