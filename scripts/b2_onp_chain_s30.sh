#!/bin/bash
# B2 on-policy B-samp (B2_onpolicy_prereg.md, frozen): collect positives with the clean 42M base (seed 1) on the same
# train pool / budget / sample seed as the 5M collection -> extract -> B-onp fine-tunes (2 lr x 2 seeds, both on the
# clean 16k bases) -> lr selection on sel_panel2 -> dev evaluations. Tickets b2onp-*; hard stop 30 GPU-h (amendment 1).
# Writes /tmp/lvr-spongn/runs_b2/onp/ONP_DONE | ONP_FAILED | ONP_STOPPED.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; M=/tmp/lvr-spongn/runs_m4; FT=/tmp/lvr-spongn/runs_b2/ft; R=/tmp/lvr-spongn/runs_b2
P=$R/onp; EV=$R/eval; X=$R/extract_onp; mkdir -p $P/logs
PANEL=$R/extract_main/sel_panel2.jsonl
G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
fail() { date > $P/ONP_FAILED; echo "$1" | mail -s "[LVR-Claude-swart] B2 on-policy FAILED" work@sirawit.space; exit 1; }
used() { python3 -c "
import json; print(round(sum(d.get('gpu_h',0) for d in map(json.loads, open('/tmp/lvr-spongn/coordination/usage.jsonl')) if d['agent']=='claude' and d['name'].startswith('b2onp-')),3))"; }
guard() { python3 -c "raise SystemExit(0 if $(used) + $1 <= 30.0 else 1)" || { date > $P/ONP_STOPPED; echo "b2onp at hard stop ($(used))" | mail -s "[LVR-Claude-swart] B2 on-policy STOPPED" work@sirawit.space; exit 0; }; }
# 1. collection: clean 42M base s1, 3 chunks x 16 shards (48 processes), 16 expansions, sample seed 31
B1=$M/b2p2b_D8w640_16k_s1
need=0; for j in 0 1 2; do [ -e $R/collect/onp_c$j/DONE ] || need=1; done
if [ $need = 1 ]; then
  guard 14
  $G --name b2onp-collect --hours 14 -- bash -c "cd $PWD; for j in 0 1 2; do MAXEXP=16 bash scripts/b2_collect.sh onp_c\$j $B1 $R/pool_main_\$j.jsonl 31 16 & done; wait"
  for j in 0 1 2; do [ -e $R/collect/onp_c$j/DONE ] || fail "collection onp_c$j"; done
fi
# 2. extraction (CPU)
if [ ! -e $X/pos.jsonl.gz ]; then
  CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=4 $PY scripts/b2_extract.py $X $R/sym/main,$R/sym/pilot $R/collect/onp_c0 $R/collect/onp_c1 $R/collect/onp_c2 > $P/extract.log 2>&1 || fail "extract"
fi
# 3. fine-tunes: B-onp on the clean 16k bases, 2 lr x 2 seeds (4 concurrent)
spec() { echo "{\"name\": \"onp_42M_Bonp_s$2_lr$1\", \"init\": \"$M/b2p2b_D8w640_16k_s$2\", \"seed\": $2, \"steps\": 3000, \"bs\": 64, \"lr\": $1, \"warmup\": 100, \"eval_every\": 3000, \"frac\": {\"pos\": 0.25}, \"files\": {\"pos\": \"$X/pos.jsonl.gz\"}, \"pos_mode\": \"samp\", \"max_pos\": 8}"; }
: > $P/ft_list.txt
for lr in 0.00003 0.0001; do for s in 1 2; do [ -e $FT/onp_42M_Bonp_s${s}_lr$lr/weights.pt ] || spec $lr $s >> $P/ft_list.txt; done; done
if [ -s $P/ft_list.txt ]; then
  guard 2
  $G --name b2onp-ft --hours 2 -- bash -c "cd $PWD; cat $P/ft_list.txt | xargs -d '\n' -P 4 -I{} sh -c 'n=\$(echo \"\$1\" | sed -E \"s/.*\\\"name\\\": \\\"([^\\\"]+)\\\".*/\\1/\"); PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OMP_NUM_THREADS=2 $PY scripts/b2_finetune.py \"\$1\" > $P/logs/\$n.log 2>&1' _ {}"
  for lr in 0.00003 0.0001; do for s in 1 2; do [ -e $FT/onp_42M_Bonp_s${s}_lr$lr/weights.pt ] || fail "fine-tune onp s$s lr$lr"; done; done
fi
# 4. lr selection on sel_panel2 (8 exp, sample seed 51), 8 shards each, 4 at a time
SO=$P/sel; mkdir -p $SO
sel_one() { local n=$1 O=$SO/$1; mkdir -p $O; [ -e $O/DONE ] && return
  for S in $(seq 0 7); do OMP_NUM_THREADS=1 $PY scripts/m4_search.py "{\"policy\": \"$FT/$n\", \"track\": \"auto\", \"thms\": \"train_theorems.jsonl\", \"only\": \"$PANEL\", \"files\": 100000, \"seed\": 0, \"shard\": $S, \"nshards\": 8, \"k\": 8, \"temp\": 1.0, \"max_exp\": 8, \"max_s\": 1800, \"tac_timeout\": 10, \"states\": \"prefix\", \"restart_guard\": true, \"reexpand\": 2.0, \"sample_seed\": 51, \"name\": \"onpsel_$n\", \"out\": \"$O\"}" > $O/shard_$S.log 2>&1 & done; wait
  if grep -l Traceback $O/shard_*.log > /dev/null 2>&1; then date > $O/FAILED; else date > $O/DONE; fi; }
export -f sel_one; export PY FT SO PANEL
ls -d $FT/onp_42M_Bonp_*/ | xargs -n1 basename > $P/sel_list.txt
need=0; while read n; do [ -e $SO/$n/DONE ] || need=1; done < $P/sel_list.txt
if [ $need = 1 ]; then
  guard 1
  $G --name b2onp-sel --hours 1.5 -- bash -c "cd $PWD; xargs -P 4 -I{} bash -c 'sel_one {}' < $P/sel_list.txt"
fi
$PY - <<PYEOF > $P/choice.json || fail "selection"
import json, glob
def n_solved(d):
    assert open(d + "/DONE")
    return sum(1 for f in glob.glob(d + "/results_*.jsonl") for l in open(f) if json.loads(l).get("verified"))
tot = {lr: sum(n_solved(f"$SO/onp_42M_Bonp_s{s}_lr{lr}") for s in (1, 2)) for lr in ("0.00003", "0.0001")}
print(json.dumps({"42M_Bonp": {"totals": tot, "lr": "0.0001" if tot["0.0001"] >= tot["0.00003"] else "0.00003"}}, indent=1))
PYEOF
# 5. evaluations: 4 runs, two per ticket, clock 1,800 s
lr=$(python3 -c "import json;print(json.load(open('$P/choice.json'))['42M_Bonp']['lr'])")
for s in 1 2; do
  todo=(); for sd in 11 12; do [ -e $EV/onp_42M_Bonp_s${s}_sd$sd/DONE ] || todo+=("onp_42M_Bonp_s${s}_sd$sd $FT/onp_42M_Bonp_s${s}_lr$lr $sd"); done
  [ ${#todo[@]} = 0 ] && continue
  guard 3.3
  printf '%s\n' "${todo[@]}" > $P/batch_now.txt
  $G --name b2onp-eval --hours 3 -- bash -c "cd $PWD; while read t p s; do MAXS=1800 NSH=20 OMP_NUM_THREADS=1 bash scripts/b2_eval_p2.sh \$t \$p \$s & done < $P/batch_now.txt; wait"
  for sd in 11 12; do [ -e $EV/onp_42M_Bonp_s${s}_sd$sd/DONE ] || fail "eval onp s$s sd$sd"; done
done
date > $P/ONP_DONE
echo "B2 on-policy complete; frozen analysis next" | mail -s "[LVR-Claude-swart] B2 on-policy done" work@sirawit.space
