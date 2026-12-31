#!/bin/bash
# phase 2: successor --only run with a 6-slot flock launcher and one lingering "failed" item.
# $1 = new|old  (old = slot released at the shell's exit, as in rev 3)
cd ~/Documents/learned-variable-recurrence
B=/tmp/lvr-spongn/fo_smoke_r4
if [ $1 = new ]; then R=$B/root; J=scripts/fo_jobs.py; else R=$B/root_old; J=$B/oldcode/fo_jobs.py; fi
export SMOKE_LOCKDIR=$B/locks_$1; rm -rf $SMOKE_LOCKDIR; mkdir -p $SMOKE_LOCKDIR
export FO_SMOKE=1 PD_N=64 LVR_RUNS=$R CUDA_VISIBLE_DEVICES='' LVR_PY=$B/wrap.sh FO_SMOKE_LINGER=fo1_B_d4_s1
/tmp/lvr-spongn/venv/bin/python $J run --gpus 0,1,2 --slots 2 --no_dispatch 23:59 --hard_stop 23:59 \
  --only fo2_A1_rinj,fo1_B_d4,fo3_adamw_warmdown_rinj_s1,fo3_adamw_warmdown_rinj_s2,fo3_muon_cosine_rinj_s1,fo3_muon_warmdown_rinj_s2,fo1_Gall_d4,fo3_,fo1_
echo "EXIT $?"
