#!/bin/bash
# Rerun the two atomic dev_hv2 policies that crashed at 20:3x on 18 Dec (my m4_search edit briefly broke Policy;
# fixed 20:44). Crashed dirs (0 results) are renamed *_crashed1218, not deleted. Runs after the chain finishes.
set -u
cd "$(dirname "$0")/.."
R=/tmp/lvr-spongn/runs_p2/dev_hv2; M=/tmp/lvr-spongn/runs_m4
while [ ! -e $R/ALL_DONE ]; do sleep 60; done
for N in tg_atomic_v1 p2C_atomic_lr0.0001; do
  [ -d $R/atomic_${N}_crashed1218 ] || mv $R/atomic_$N $R/atomic_${N}_crashed1218
done
rm -f $R/ALL_DONE
STATES=prefix bash scripts/p2_dev.sh hv2 atomic:$M/tg_atomic_v1 atomic:$M/p2C_atomic_lr0.0001
