#!/bin/bash
# rtok_protocol Amendment 3: extra search repeats (C x1, S16P x2, CP x2), each its own isolated ticket.
cd /home/c/spongn/Documents/learned-variable-recurrence
PY=/tmp/lvr-spongn/venv/bin/python; G="$PY /tmp/lvr-spongn/coordination/gpucoord.py run --agent claude --sentinel-dir $PWD"
R=/tmp/lvr-spongn/runs_m4; NOTE=/tmp/lvr-spongn/coordination/notes.md
rep() { $G --name rtok-rep-$1-$2 --hours 0.4 --isolated -- env NOWAIT=1 STATES=prefix GUARD=true bash scripts/p2_dev.sh $1 auto:$2
        [ -e /tmp/lvr-spongn/runs_p2/dev_$1/auto_$(basename $2)/DONE ] || echo "$(date) rep $1 $2 FAILED" >> $R/RTOK_REP_FAILED; }
rep rtok_rep3 $R/rtok_C_lr0.001
rep rtok_rep2 $R/rtok_S16P_lr0.001
rep rtok_rep3 $R/rtok_S16P_lr0.001
until [ -e $R/RTOK_S2B_DONE ] || [ -e $R/RTOK_S2B_FAILED ]; do sleep 60; done
if [ -e $R/RTOK_S2B_DONE ]; then
  BEST=$(tail -1 $R/rtok_pick.log | awk '{print $NF}')
  [ -d "$BEST" ] && { rep rtok_rep2 $BEST; rep rtok_rep3 $BEST; }
fi
date > $R/RTOK_REP_DONE
