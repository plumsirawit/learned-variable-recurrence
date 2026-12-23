#!/bin/bash
# B2 Phase I lr selection (B2_phaseI_prereg.md §3): every fine-tuned checkpoint searched once on sel_panel
# (sel_panel2: 200 train-split theorems, 10 from each of 20 files outside all collection pools; amendment 2), S3 k 8, 8 expansions, sample seed 51, harness v2.
# 6 checkpoints concurrently x 8 shards, inside ONE gpucoord ticket. Outer: b2_phase1_sel.sh ; inner: ... inner
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; FT=/tmp/lvr-spongn/runs_b2/ft; SO=/tmp/lvr-spongn/runs_b2/sel2
PANEL=/tmp/lvr-spongn/runs_b2/extract_main/sel_panel2.jsonl
if [ "$1" != inner ]; then
  [ -e $FT/PHASE1_FT_DONE ] || { echo "fine-tunes not done" >&2; exit 1; }
  $PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD --name b2-phase1-sel --hours 2 -- bash scripts/b2_phase1_sel.sh inner
  [ -e $SO/SEL_DONE ] || { echo "see $SO" | mail -s "[LVR-Claude-swart] B2 Phase I lr selection FAILED" work@sirawit.space; exit 1; }
  exit 0
fi
one() {  # checkpoint name
  local n=$1 O=$SO/$1; mkdir -p $O; [ -e $O/DONE ] && return
  for S in $(seq 0 7); do
    $PY scripts/m4_search.py "{\"policy\": \"$FT/$n\", \"track\": \"auto\", \"thms\": \"train_theorems.jsonl\", \"only\": \"$PANEL\", \"files\": 100000, \"seed\": 0, \"shard\": $S, \"nshards\": 8, \"k\": 8, \"temp\": 1.0, \"max_exp\": 8, \"max_s\": 600, \"tac_timeout\": 10, \"states\": \"prefix\", \"restart_guard\": true, \"reexpand\": 2.0, \"sample_seed\": 51, \"name\": \"sel_$n\", \"out\": \"$O\"}" > $O/shard_$S.log 2>&1 &
  done
  wait
  if grep -l Traceback $O/shard_*.log > /dev/null 2>&1; then date > $O/FAILED; else date > $O/DONE; fi
}
export -f one; export PY FT SO PANEL
ls -d $FT/p1_*/ | xargs -n1 basename | OMP_NUM_THREADS=1 xargs -P 6 -I{} bash -c 'one {}'
n_ok=$(ls $SO/p1_*/DONE 2>/dev/null | wc -l)
if [ "$n_ok" = 36 ]; then rm -f $SO/SEL_FAILED; date > $SO/SEL_DONE; else echo "$n_ok/36" > $SO/SEL_FAILED; fi
