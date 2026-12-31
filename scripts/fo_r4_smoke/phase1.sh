#!/bin/bash
# phase 1: real smoke grids (needed for F3 selection), then mark "rev 3 completed" items as done
set -e; cd ~/Documents/learned-variable-recurrence
R=/tmp/lvr-spongn/fo_smoke_r4/root; rm -rf $R; mkdir -p $R; cp /tmp/lvr-spongn/runs_m4/vocab.json $R/
export FO_SMOKE=1 PD_N=64 LVR_RUNS=$R CUDA_VISIBLE_DEVICES=''
P=/tmp/lvr-spongn/venv/bin/python
$P scripts/fo_jobs.py run --gpus 0,1,2 --slots 2 --no_dispatch 23:59 --hard_stop 23:59 --only fo3g_
for n in fo1_B_rinj_s1 fo1_B_rinj_s2 fo1_Gall_rinj_s1 fo1_Gall_rinj_s2 fo1_Gsum_rinj_s1 fo1_Gsum_rinj_s2 \
         fo3_muon_warmdown_rinj_s1 fo3_muon_cosine_rinj_s2 fo3_muon_cosine_d4_s1 fo3_muon_cosine_d4_s2 \
         fo3_adamw_warmdown_d4_s1 fo3_adamw_warmdown_d4_s2 fo3_muon_warmdown_d4_s2; do
  mkdir -p $R/$n; echo '{"marker": "phase1"}' > $R/$n/result.json
  case $n in *rinj*) echo '{}' > $R/$n/depth.json;; esac
done
cp -a $R /tmp/lvr-spongn/fo_smoke_r4/root_old
echo PHASE1 DONE
