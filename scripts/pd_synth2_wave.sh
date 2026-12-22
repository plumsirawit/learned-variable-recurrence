#!/bin/bash
# Programme D synthetic v2 wave: two runs concurrently, 1 thread each (cap 2 cores). Usage: pd_synth2_wave.sh SEED STEPS FAM1 FAM2
cd /home/c/spongn/Documents/learned-variable-recurrence
export CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1; PY=/tmp/lvr-spongn/venv/bin/python; S=$1; N=$2
mkdir -p /tmp/lvr-spongn/runs_pd2
for F in $3 $4; do
  nice -n 5 $PY scripts/pd_synth2.py train "{\"name\": \"${F}_s$S\", \"family\": \"$F\", \"seed\": $S, \"steps\": $N}" > /tmp/lvr-spongn/runs_pd2/${F}_s$S.log 2>&1 &
done
wait; date > /tmp/lvr-spongn/runs_pd2/WAVE_${3}_${4}_s${S}_DONE
