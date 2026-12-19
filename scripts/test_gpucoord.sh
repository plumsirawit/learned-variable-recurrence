#!/bin/bash
# Self-test of lvr/gpucoord.py in a throwaway coordination dir (no GPU use). Prints PASS/FAIL lines.
set -u
cd "$(dirname "$0")/.."
export LVR_COORD=$(mktemp -d); PY=${PY:-python3}; G="$PY -m lvr.gpucoord"
LOG=$LVR_COORD/t.log; ok=1
job() { $G run --agent $1 --name $2 --hours 0.01 --poll 0.2 -- bash -c "echo start $2 \$(date +%s.%N) >> $LOG; sleep $3; echo end $2 \$(date +%s.%N) >> $LOG"; }
# T1 FIFO + mutual exclusion
job a j1 1.5 2>/dev/null & sleep 0.3; job b j2 0.5 2>/dev/null & sleep 0.3; job a j3 0.5 2>/dev/null & wait
order=$(awk '{print $1$2}' $LOG | tr '\n' ' ')
[ "$order" = "startj1 endj1 startj2 endj2 startj3 endj3 " ] && echo "PASS T1 FIFO/exclusive: $order" || { echo "FAIL T1 $order"; ok=0; }
# T2 lock survives a killed wrapper while the workload lives
$G run --agent a --name long --hours 0.01 -- sleep 4 2>/dev/null & W=$!; sleep 1; kill -9 $W; sleep 0.5
$G status | grep -q "lock: HELD" && echo "PASS T2 held after wrapper SIGKILL" || { echo "FAIL T2"; ok=0; }
sleep 3.5; $G status | grep -q "lock: FREE" && echo "PASS T2b released after workload exit" || { echo "FAIL T2b"; ok=0; }
# T3 stale ticket of a dead pid is ignored
mkdir -p $LVR_COORD/requests; echo '{"agent":"x","name":"stale","pid":999999,"requested":"t"}' > $LVR_COORD/requests/0_x_999999.json
timeout 10 $G run --agent b --name afterstale --hours 0.01 --poll 0.2 -- true 2>/dev/null && echo "PASS T3 stale ticket ignored" || { echo "FAIL T3"; ok=0; }
# T4 a waiter paused by its own STOP does not block others; PAUSE_GPU blocks everyone
S=$(mktemp -d); touch $S/STOP
$G run --agent a --name paused --hours 0.01 --poll 0.2 --sentinel-dir $S -- true 2>/dev/null & P=$!; sleep 0.6
timeout 10 $G run --agent b --name other --hours 0.01 --poll 0.2 -- true 2>/dev/null && echo "PASS T4 paused waiter skipped" || { echo "FAIL T4"; ok=0; }
rm $S/STOP; timeout 10 bash -c "wait $P" 2>/dev/null; wait $P && echo "PASS T4b paused waiter runs after STOP removed" || { echo "FAIL T4b"; ok=0; }
touch $LVR_COORD/PAUSE_GPU
timeout 2 $G run --agent b --name blocked --hours 0.01 --poll 0.2 -- true 2>/dev/null; [ $? -eq 124 ] && echo "PASS T5 PAUSE_GPU blocks" || { echo "FAIL T5"; ok=0; }
rm $LVR_COORD/PAUSE_GPU
# T6 usage log
[ "$(wc -l < $LVR_COORD/usage.jsonl)" -ge 6 ] && echo "PASS T6 usage logged ($(wc -l < $LVR_COORD/usage.jsonl) rows)" || { echo "FAIL T6"; ok=0; }
rm -rf $LVR_COORD $S
[ $ok = 1 ] && echo ALL PASS || { echo SOME FAILED; exit 1; }
