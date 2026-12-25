#!/bin/bash
# B2 Phase IIb (B2_phaseIIb_prereg.md, frozen): data-scaled 42M bases (16k steps) -> fine-tunes (42M x 2 arms x 2 lr x 2 seeds) ->
# lr selection on sel_panel2 -> evaluations (710 dev, 32 exp, sd 11/12). Tickets b2p2-*; hard stop 40 GPU-h.
# Writes /tmp/lvr-spongn/runs_b2/p2b/P2B_DONE | P2B_FAILED | P2B_STOPPED.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; M=/tmp/lvr-spongn/runs_m4; FT=/tmp/lvr-spongn/runs_b2/ft; E=/tmp/lvr-spongn/runs_b2/extract_main
P=/tmp/lvr-spongn/runs_b2/p2b; EV=/tmp/lvr-spongn/runs_b2/eval; mkdir -p $P/logs
PANEL=$E/sel_panel2.jsonl
G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
fail() { date > $P/P2B_FAILED; echo "$1" | mail -s "[LVR-Claude-swart] B2 Phase IIb FAILED" work@sirawit.space; exit 1; }
used() { python3 -c "
import json; print(round(sum(d.get('gpu_h',0) for d in map(json.loads, open('/tmp/lvr-spongn/coordination/usage.jsonl')) if d['agent']=='claude' and d['name'].startswith('b2p2b-')),3))"; }
guard() { python3 -c "raise SystemExit(0 if $(used) + $1 <= 22.0 else 1)" || { date > $P/P2B_STOPPED; echo "b2p2b at hard stop ($(used))" | mail -s "[LVR-Claude-swart] B2 Phase IIb STOPPED" work@sirawit.space; exit 0; }; }
# 1. 42M bases
todo=""; for s in 1 2; do [ -e $M/b2p2b_D8w640_16k_s$s/weights.pt ] || todo="$todo $s"; done
if [ -n "$todo" ]; then
  guard 8
  $G --name b2p2b-base42 --hours 2.5 -- bash -c "cd $PWD; for s in $todo; do PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OMP_NUM_THREADS=2 $PY scripts/train_tacgen.py \"{\\\"seed\\\": \$s, \\\"track\\\": \\\"auto\\\", \\\"steps\\\": 16000, \\\"bs\\\": 64, \\\"warmup\\\": 1000, \\\"eval_every\\\": 5000, \\\"goal_max\\\": 1200, \\\"device\\\": \\\"cuda\\\", \\\"threads\\\": 2, \\\"vram_frac\\\": 0.45, \\\"L\\\": 8, \\\"d\\\": 640, \\\"h\\\": 10, \\\"ffn\\\": 2816, \\\"apps_per_mb\\\": 2, \\\"lr\\\": 0.0006, \\\"name\\\": \\\"b2p2b_D8w640_16k_s\$s\\\", \\\"compile\\\": true}\" > $P/logs/base42_s\$s.log 2>&1 & done; wait"
  for s in 1 2; do [ -e $M/b2p2b_D8w640_16k_s$s/weights.pt ] || fail "42M base s$s (see $P/logs)"; done
fi
base() { case $1 in 10M) echo $M/sv2c0_D8_lr0.003_s$2 ;; 42M) echo $M/b2p2b_D8w640_16k_s$2 ;; esac; }
spec() { local z=$1 a=$2 lr=$3 s=$4 x
  case $a in
    Ax)    x="\"frac\": {\"extra\": 0.25}, \"files\": {\"extra\": \"$E/axh.jsonl.gz\"}" ;;
    Bsamp) x="\"frac\": {\"pos\": 0.25}, \"files\": {\"pos\": \"$E/pos.jsonl.gz\"}, \"pos_mode\": \"samp\", \"max_pos\": 8" ;;
  esac
  echo "{\"name\": \"p2b_${z}_${a}_s${s}_lr${lr}\", \"init\": \"$(base $z $s)\", \"seed\": $s, \"steps\": 3000, \"bs\": 64, \"lr\": $lr, \"warmup\": 100, \"eval_every\": 3000, $x}"; }
# 2. fine-tunes (4 concurrent)
: > $P/ft_list.txt
for z in 42M; do for a in Ax Bsamp; do for lr in 0.00003 0.0001; do for s in 1 2; do
  [ -e $FT/p2b_${z}_${a}_s${s}_lr${lr}/weights.pt ] || spec $z $a $lr $s >> $P/ft_list.txt
done; done; done; done
if [ -s $P/ft_list.txt ]; then
  guard 3
  $G --name b2p2b-ft --hours 3 -- bash -c "cd $PWD; cat $P/ft_list.txt | while read -r S; do echo \"\$S\"; done | xargs -d '\n' -P 4 -I{} sh -c 'n=\$(echo \"\$1\" | sed -E \"s/.*\\\"name\\\": \\\"([^\\\"]+)\\\".*/\\1/\"); PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OMP_NUM_THREADS=2 $PY scripts/b2_finetune.py \"\$1\" > $P/logs/\$n.log 2>&1' _ {}"
  for z in 42M; do for a in Ax Bsamp; do for lr in 0.00003 0.0001; do for s in 1 2; do
    [ -e $FT/p2b_${z}_${a}_s${s}_lr${lr}/weights.pt ] || fail "fine-tune p2b_${z}_${a}_s${s}_lr${lr}"; done; done; done; done
fi
# 3. lr selection on sel_panel2 (8 exp, sample seed 51), 8 shards each, 4 checkpoints at a time
SO=$P/sel; mkdir -p $SO
sel_one() { local n=$1 O=$SO/$1; mkdir -p $O; [ -e $O/DONE ] && return
  for S in $(seq 0 7); do OMP_NUM_THREADS=1 $PY scripts/m4_search.py "{\"policy\": \"$FT/$n\", \"track\": \"auto\", \"thms\": \"train_theorems.jsonl\", \"only\": \"$PANEL\", \"files\": 100000, \"seed\": 0, \"shard\": $S, \"nshards\": 8, \"k\": 8, \"temp\": 1.0, \"max_exp\": 8, \"max_s\": 1800, \"tac_timeout\": 10, \"states\": \"prefix\", \"restart_guard\": true, \"reexpand\": 2.0, \"sample_seed\": 51, \"name\": \"p2bsel_$n\", \"out\": \"$O\"}" > $O/shard_$S.log 2>&1 & done; wait
  if grep -l Traceback $O/shard_*.log > /dev/null 2>&1; then date > $O/FAILED; else date > $O/DONE; fi; }
export -f sel_one; export PY FT SO PANEL
ls -d $FT/p2b_*/ | xargs -n1 basename > $P/sel_list.txt
need=0; while read n; do [ -e $SO/$n/DONE ] || need=1; done < $P/sel_list.txt
if [ $need = 1 ]; then
  guard 4
  $G --name b2p2b-sel --hours 3 -- bash -c "cd $PWD; xargs -P 4 -I{} bash -c 'sel_one {}' < $P/sel_list.txt"
fi
$PY - <<PYEOF > $P/choice.json || fail "selection"
import json, glob
def n_solved(d):
    return sum(1 for f in glob.glob(d + "/results_*.jsonl") for l in open(f) if json.loads(l).get("verified"))
ch = {}
for z in ("42M",):
    for a in ("Ax", "Bsamp"):
        tot = {lr: sum(n_solved(f"$SO/p2b_{z}_{a}_s{s}_lr{lr}") for s in (1, 2)) for lr in ("0.00003", "0.0001")}
        for lr in tot:
            for s in (1, 2):
                assert open(f"$SO/p2b_{z}_{a}_s{s}_lr{lr}/DONE") and True
        ch[f"{z}_{a}"] = {"totals": tot, "lr": "0.0001" if tot["0.0001"] >= tot["0.00003"] else "0.00003"}
print(json.dumps(ch, indent=1))
PYEOF
# 4. evaluations: 42M two per ticket
JOBS=(); for z in 42M; do for a in Ax Bsamp; do lr=$(python3 -c "import json;print(json.load(open('$P/choice.json'))['${z}_${a}']['lr'])"); for s in 1 2; do for sd in 11 12; do
  JOBS+=("p2b_${z}_${a}_s${s}_sd${sd} $FT/p2b_${z}_${a}_s${s}_lr${lr} $sd $z"); done; done; done; done
i=0; while [ $i -lt ${#JOBS[@]} ]; do
  set -- ${JOBS[$i]}; per=3; [ "$4" = 42M ] && per=2
  batch=("${JOBS[@]:$i:$per}"); i=$((i + per)); todo=()
  for j in "${batch[@]}"; do set -- $j; [ -e $EV/$1/DONE ] || todo+=("$j"); done
  [ ${#todo[@]} = 0 ] && continue
  guard 2.5
  printf '%s\n' "${todo[@]}" > $P/batch_now.txt
  $G --name b2p2b-eval --hours 3 -- bash -c "cd $PWD; while read t p s z; do MAXS=1800 NSH=20 OMP_NUM_THREADS=1 bash scripts/b2_eval_p2.sh \$t \$p \$s & done < $P/batch_now.txt; wait"
  for j in "${todo[@]}"; do set -- $j; [ -e $EV/$1/DONE ] || fail "eval $1"; done
done
date > $P/P2B_DONE
echo "B2 Phase IIb complete; G3b analysis next" | mail -s "[LVR-Claude-swart] B2 Phase IIb done" work@sirawit.space
