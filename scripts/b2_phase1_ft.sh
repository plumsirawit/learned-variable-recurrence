#!/bin/bash
# B2 Phase I fine-tunes (reports/science_v2/B2_phaseI_prereg.md §1-2): 9 arms x 2 seeds x 2 lr = 36 runs, 4 concurrent (6 OOMed on 23 Dec: about 7-9 GiB each),
# inside ONE gpucoord ticket. Skips runs whose weights.pt exists. Writes ft/PHASE1_FT_DONE or _FAILED.
# Usage (inner, under gpucoord): b2_phase1_ft.sh inner      Outer: b2_phase1_ft.sh
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; E=/tmp/lvr-spongn/runs_b2/extract_main; FT=/tmp/lvr-spongn/runs_b2/ft
if [ "$1" != inner ]; then
  $PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD --name b2-phase1-ft --hours 4 -- bash scripts/b2_phase1_ft.sh inner
  [ -e $FT/PHASE1_FT_DONE ] || { echo "see $FT" | mail -s "[LVR-Claude-swart] B2 Phase I fine-tunes FAILED" work@sirawit.space; exit 1; }
  exit 0
fi
spec() {  # arm seed lr
  local a=$1 s=$2 lr=$3 extra=""
  case $a in
    A)      extra='"frac": {}' ;;
    Ax)     extra="\"frac\": {\"extra\": 0.25}, \"files\": {\"extra\": \"$E/axh.jsonl.gz\"}" ;;
    Bsamp)  extra="\"frac\": {\"pos\": 0.25}, \"files\": {\"pos\": \"$E/pos.jsonl.gz\"}, \"pos_mode\": \"samp\", \"max_pos\": 8" ;;
    Bset)   extra="\"frac\": {\"pos\": 0.25}, \"files\": {\"pos\": \"$E/pos.jsonl.gz\"}, \"pos_mode\": \"set\", \"max_pos\": 8" ;;
    C)      extra="\"frac\": {\"extra\": 0.25}, \"files\": {\"extra\": \"$E/ei.jsonl.gz\"}" ;;
    Cnosym) extra="\"frac\": {\"extra\": 0.25}, \"files\": {\"extra\": \"$E/ei_nosym.jsonl.gz\"}" ;;
    Dtraj)  extra="\"frac\": {}, \"files\": {\"val\": \"$E/val.jsonl.gz\"}, \"aux\": {\"val\": 0.1, \"val_target\": \"traj\"}, \"bs_aux\": 64" ;;
    Dmin)   extra="\"frac\": {}, \"files\": {\"val\": \"$E/val.jsonl.gz\"}, \"aux\": {\"val\": 0.1, \"val_target\": \"min\"}, \"bs_aux\": 64" ;;
    E)      extra="\"frac\": {}, \"files\": {\"app\": \"$E/app.jsonl.gz\"}, \"aux\": {\"app\": 0.1}, \"bs_aux\": 64" ;;
  esac
  echo "{\"name\": \"p1_${a}_s${s}_lr${lr}\", \"init\": \"/tmp/lvr-spongn/runs_m4/sv2c0_D4_lr0.001_s${s}\", \"seed\": $s, \"steps\": 3000, \"bs\": 64, \"lr\": $lr, \"warmup\": 100, \"eval_every\": 3000, $extra}"
}
export PY FT; export -f spec 2>/dev/null
LIST=$FT/phase1_list.txt; : > $LIST
for s in 1 2; do for lr in 0.0001 0.0003; do for a in A Ax Bsamp Bset C Cnosym Dtraj Dmin E; do   # arms vary fastest: early waves hit every code path
  n=p1_${a}_s${s}_lr${lr}; [ -e $FT/$n/weights.pt ] && continue; spec $a $s $lr >> $LIST
done; done; done
echo "runs to do: $(wc -l < $LIST)"
mkdir -p $FT/logs
cat $LIST | PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OMP_NUM_THREADS=2 xargs -d '\n' -P 4 -I{} bash -c 'S="$1"; n=$(echo "$S" | sed -E "s/.*\"name\": \"([^\"]+)\".*/\1/"); $PY scripts/b2_finetune.py "$S" > $FT/logs/$n.log 2>&1' _ {}
miss=0; for a in A Ax Bsamp Bset C Cnosym Dtraj Dmin E; do for s in 1 2; do for lr in 0.0001 0.0003; do
  [ -e $FT/p1_${a}_s${s}_lr${lr}/weights.pt ] || { echo "missing p1_${a}_s${s}_lr${lr}"; miss=1; }
done; done; done
if [ $miss = 0 ]; then rm -f $FT/PHASE1_FT_FAILED; date > $FT/PHASE1_FT_DONE; else date > $FT/PHASE1_FT_FAILED; fi
