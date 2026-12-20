#!/bin/bash
# Science v2 C0 on swart: throughput (isolated, 4 arms x 400 steps) then lr selection (8 runs, 3 concurrent).
# Swart rule (owner, 20 Dec): full priority; dquell's yield.sh preempts itself when we touch the GPU.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
R=/tmp/lvr-spongn/runs_m4
# Waits until no other user's process is on the GPU (their wrapper yields within ~10 s once we hold a context).
export WAIT_OTHERS='for t in $(seq 1 60); do n=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | while read p; do ps -o user= -p $p; done | grep -vc "^spongn$"); [ "$n" = 0 ] && exit 0; sleep 5; done; echo "other GPU user still present after 5 min" | mail -s "[LVR] swart: other GPU user did not yield" work@sirawit.space; exit 1'
HOLD='$PY -c "import torch,time; x=torch.zeros(1,device=\"cuda\"); time.sleep(600)" & H=$!; bash -c "$WAIT_OTHERS" || { kill $H; exit 1; }; kill $H; wait $H 2>/dev/null'
$G --name sv2-c0-throughput --hours 0.4 --isolated -- bash -c "PY=$PY; $HOLD; for i in 1 2 3 4; do S=\$(sed -n \${i}p configs/sv2_c0_tput.jsonl); $PY scripts/train_tacgen.py \"\$S\" || exit 1; done"
for a in D4 D8 R G4; do [ -e $R/sv2c0_tput_$a/result.json ] || { date > $R/SV2_TPUT_FAILED; exit 1; }; done
date > $R/SV2_TPUT_DONE
# lr selection: waves of 3 concurrent runs (max-3 rule), each acquisition <= 4 h.
for w in "1 2 3" "4 5 6" "7 8"; do
  $G --name "sv2-c0-lrsel-$(echo $w|tr ' ' -)" --hours 4 -- bash -c "PY=$PY; $HOLD; for i in $w; do S=\$(sed -n \${i}p configs/sv2_c0_lrsel.jsonl); $PY scripts/train_tacgen.py \"\$S\" > $R/lrsel_\$i.log 2>&1 & done; wait"
done
for n in $(python3 -c 'import json;[print(json.loads(l)["name"]) for l in open("configs/sv2_c0_lrsel.jsonl")]'); do
  [ -e $R/$n/result.json ] || { date > $R/SV2_LRSEL_FAILED; exit 1; }; done
date > $R/SV2_LRSEL_DONE
