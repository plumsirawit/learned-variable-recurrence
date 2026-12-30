#!/bin/bash
# F4 stage 1 (spec §3-§4 + addendum 1): after the swart follow-on launcher (lp_followon.sh) has exited, take one
# gpucoord ticket for the label searches (6 cells, ~4-4.5 h at Pilot 1 concurrency; hours are declared, the run is
# one indivisible wave). Pre-flight: once >= 500 train targets are searched, project cal positives; if < 300, queue the
# extension ticket (cells c6-c9, the next 4,000 targets) immediately (FIFO: runs right after). Then build the labels.
# Log: /tmp/lvr-spongn/learnpilots/f4/queue.log
cd /home/c/spongn/Documents/learned-variable-recurrence
L=/tmp/lvr-spongn/learnpilots/f4; GC=/tmp/lvr-spongn/coordination/gpucoord.py; PY=/tmp/lvr-spongn/venv/bin/python
log() { echo "$(date -Is) $*"; }
while pgrep -f "[l]p_followon.sh" > /dev/null; do sleep 60; done
log "follow-on launcher has exited; queueing f4-labels"
python3 $GC run --agent claude --name f4-labels --hours 4.5 -- scripts/f4_labels.sh > $L/labels_ticket.log 2>&1 &
TP=$!
EXT=0
while kill -0 $TP 2>/dev/null; do
  n=$(cat $L/labels/c[0-3]/results_*.jsonl 2>/dev/null | wc -l)
  if [ $EXT = 0 ] && [ "$n" -ge 500 ]; then
    P=$($PY scripts/f4_build_labels.py --dry | $PY -c "import json,sys; print(json.load(sys.stdin)['projected_cal_positives'])")
    log "pre-flight at $n train targets searched: projected cal positives $P"
    if [ "$P" != "None" ] && [ "$P" -lt 300 ]; then
      log "pre-flight: below 300 -> queueing the extension ticket (c6-c9)"
      CELLS="c6:lp1_atom4p_s1:train:7 c7:lp1_atom4p_s1:train:7 c8:lp1_atom4p_s2:train:7 c9:lp1_atom4p_s2:train:7" \
        python3 $GC run --agent claude --name f4-labels-ext --hours 4.5 -- scripts/f4_labels.sh > $L/labels_ext_ticket.log 2>&1 &
      EP=$!; EXT=1
    else
      EXT=2; log "pre-flight: no extension"
    fi
  fi
  sleep 120
done
log "f4-labels ticket done: $(tail -6 $L/labels_ticket.log | tr '\n' ' ')"
[ $EXT = 1 ] && { wait $EP; log "f4-labels-ext done: $(tail -5 $L/labels_ext_ticket.log | tr '\n' ' ')"; }
$PY scripts/f4_build_labels.py > $L/labels_stats_final.json 2>&1
log "labels built: $(tr -d '\n ' < $L/labels_stats_final.json | cut -c1-600)"
log "STAGE1 DONE"
