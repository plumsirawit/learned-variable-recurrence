#!/bin/bash
# R-LN search check: 4 S3 searches (2 seeds x runs a, b), each with the GPU alone, then the frozen analysis.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; R=/tmp/lvr-spongn/runs_m4; P2=/tmp/lvr-spongn/runs_p2
G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
fail() { date > $R/RLN_SEARCH_FAILED; echo "$1" | mail -s "[LVR-Claude-swart] R-LN search check FAILED" work@sirawit.space; exit 1; }
budget_ok() { python3 -c "
import json
t = sum(d.get('gpu_h', 0) for d in map(json.loads, open('/tmp/lvr-spongn/coordination/usage.jsonl')) if d['name'].startswith('rln-search'))
print('rln search GPU-h so far', round(t, 2)); raise SystemExit(0 if t + 1.1 <= 5.0 else 1)"; }
for tag in rln_s3a rln_s3b; do for s in 1 2; do
  ck=rln_s1_R_ln_lr0.001_s$s
  [ -e $P2/dev_$tag/auto_$ck/DONE ] && continue
  budget_ok || fail "budget guard: next search $tag $ck would exceed 5.0 GPU-h"
  $G --name "rln-search-$tag-s$s" --hours 1.5 --isolated -- env NOWAIT=1 NSH=32 STATES=prefix GUARD=true EXTRA='"reexpand": 2.0' bash scripts/p2_dev.sh $tag auto:$R/$ck
  [ -e $P2/dev_$tag/auto_$ck/DONE ] || fail "search $tag $ck"
done; done
$PY scripts/rln_search_analyze.py > $R/rln_search_analyze.log 2>&1 || fail "analysis"
date > $R/RLN_SEARCH_DONE
