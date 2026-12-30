#!/bin/bash
# Follow-on launcher (30 Dec): Pilot 2 wave 1 -> wave 2 (spec §5, pre-wave cap checks §6) -> Probe 1 A2 (probe1 spec §2).
# Each search wave is one gpucoord ticket running the pinned scripts/lp_pilot2_search.sh. Run in tmux lvr-jobs.
set -u
cd /home/c/spongn/Documents/learned-variable-recurrence
L=/tmp/lvr-spongn/learnpilots; GC=/tmp/lvr-spongn/coordination/gpucoord.py
waitfor() { until [ -s $L/diag/$1.json ]; do sleep 120; done; echo "$(date -Is) ready: $1"; }
p2gpu() { python3 -c "
import json; print(round(sum(d['gpu_h'] for d in map(json.loads, open('/tmp/lvr-spongn/coordination/usage.jsonl'))
 if d['name'].startswith(('lp2_','lp-tput-p2','lp-probe-p2','lp2-'))),3))"; }
coreh() { python3 -c "
import re,sys,glob; t=0
for c in sys.argv[1:]:
  for f in glob.glob('$L/search/'+c+'/systemd.txt'):
    m=re.search(r'CPU time consumed: (?:(\d+)h )?(?:(\d+)min )?([\d.]+)s', open(f).read())
    if m: t+=int(m.group(1) or 0)*3600+int(m.group(2) or 0)*60+float(m.group(3))
print(round(t/3600,2))" "$@"; }
# --- wave 1 (primary H-D1) ---
waitfor lp2_c3_s2_b
G=$(p2gpu); python3 -c "import sys; sys.exit(0 if $G + 4.8 + 1.2 + 1.2 <= 20 else 1)" || { echo "ABORT wave1: P2 GPU-h $G + projections > 20"; exit 4; }
echo "$(date -Is) wave1 start (P2 GPU-h used $G)"
CELLS="lp2_dc_s1_r12:12 lp2_dc_s2_r12:12 lp2_c3_s1_b:3 lp2_c3_s2_b:3" python3 $GC run --agent claude --name lp2-wave1 --hours 4 -- scripts/lp_pilot2_search.sh
W1=$(coreh lp2_dc_s1_r12_t12 lp2_dc_s2_r12_t12 lp2_c3_s1_b_t3 lp2_c3_s2_b_t3); echo "$(date -Is) wave1 done; core-h $W1; P2 GPU-h $(p2gpu)"
# --- wave 2 ---
waitfor lp2_c3i_s1_b
G=$(p2gpu); python3 -c "import sys; sys.exit(0 if $G + 1.5 <= 20 and $W1 + 14 + 5 <= 100 else 1)" || { echo "ABORT wave2: cap (GPU $G, wave1 core-h $W1)"; exit 4; }
echo "$(date -Is) wave2 start"
CELLS="lp2_dc_s1_r12:3 lp2_c3i_s1_b:3" python3 $GC run --agent claude --name lp2-wave2 --hours 2 -- scripts/lp_pilot2_search.sh
echo "$(date -Is) wave2 done; core-h $(coreh lp2_dc_s1_r12_t3 lp2_c3i_s1_b_t3); P2 GPU-h $(p2gpu)"
# --- Probe 1 A2: prefix (6,1),(6,2) of the priority list (cap 6 GPU-h / 30 core-h; A1 used 0.78 GPU-h) ---
echo "$(date -Is) probe1 A2 start"
CELLS="lp1_all_s1:6 lp1_all_s2:6" python3 $GC run --agent claude --name probe1-a2 --hours 2.5 -- scripts/lp_pilot2_search.sh
echo "$(date -Is) probe1 A2 done; core-h $(coreh lp1_all_s1_t6 lp1_all_s2_t6)"
