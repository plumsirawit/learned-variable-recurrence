#!/bin/bash
# Programme D synthetic wave: two runs concurrently, 1 thread each (Programme D cap: 2 cores). Usage: pd_synth_wave.sh SEED STEPS
cd /home/c/spongn/Documents/learned-variable-recurrence
export CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1; PY=/tmp/lvr-spongn/venv/bin/python; S=$1; N=${2:-4000}
mkdir -p /tmp/lvr-spongn/runs_pd
for F in rln mom; do
  nice -n 5 $PY scripts/pd_synth.py train "{\"name\": \"${F}_s$S\", \"family\": \"$F\", \"seed\": $S, \"steps\": $N}" > /tmp/lvr-spongn/runs_pd/${F}_s$S.log 2>&1 &
done
wait; date > /tmp/lvr-spongn/runs_pd/WAVE_s${S}_DONE
