#!/bin/bash
# Re-queue of the S2b CP searches after the 14:09 loader crash (m4_search dispatch fixed): CP search + 2 repeats
# (rtok_protocol Amendments 2-3), each its own isolated ticket; abort on missing DONE.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
R=/tmp/lvr-spongn/runs_m4; NOTE=/tmp/lvr-spongn/coordination/notes.md; CP=$R/rtok_CP_lr0.001
for T in rtok_s2 rtok_rep2 rtok_rep3; do
  $G --name rtok-cp-search-$T --hours 0.5 --isolated -- env NOWAIT=1 STATES=prefix GUARD=true bash scripts/p2_dev.sh $T auto:$CP
  [ -e /tmp/lvr-spongn/runs_p2/dev_$T/auto_rtok_CP_lr0.001/DONE ] || { date > $R/RTOK_CP_FAILED
    echo "- $(date '+%F %H:%M %Z') claude: my CP chain aborted at $T (no further tickets from it)." >> $NOTE; exit 1; }
done
date > $R/RTOK_CP_DONE
