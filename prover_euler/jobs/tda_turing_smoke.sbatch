#!/bin/bash
# Addendum 1 decision smoke on Turing (fp16 + GradScaler). MODE=r3: r-bar 3 seed 1 on the 30k schedule to step 5,000
# (A1 log every 1,000), vs the 4090 bf16 2x2 log at 5k; plus fp16 eval of the 2x2 bf16 INJ s1 checkpoint at r = 3.
# MODE=r32: r-bar 32 seed 1 on the P schedule (30k) to step 1,000 (log every 500): stability, memory, step rate.
#SBATCH -A ls_math
#SBATCH --job-name=pe-tdatsm
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=20g
#SBATCH --time=03:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
W="$PE_ROOT/work/pdn"; export PD_DS="$W/ds" PD_RUNS="$W/tsmoke" PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OMP_NUM_THREADS=2
mkdir -p "$PD_RUNS"; cp "$W/runs/vocab.json" "$PD_RUNS/"; cd "$PE_CODE/pd_fp16"
echo "DEVICE $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader) job=$SLURM_JOB_ID"
if [ "$MODE" = r3 ]; then RB=3; EE=1000; STOP=5000; else RB=32; EE=500; STOP=1000; fi
SPEC="{\"seed\": 1, \"track\": \"auto\", \"steps\": 30000, \"bs\": 64, \"warmup\": 1000, \"eval_every\": $EE, \"goal_max\": 1200, \"device\": \"cuda\", \"threads\": 2, \"vram_frac\": 0.9, \"loop\": {\"pre\": 1, \"core\": 2, \"coda\": 1, \"r\": $RB, \"ln\": true}, \"pd\": \"inj\", \"lr\": 0.001, \"name\": \"tsm_r${RB}_s1\", \"compile\": true, \"amp\": \"fp16\", \"a2_ref\": \"$W/runs/pdn_inj_n0_s1/log.jsonl\"}"
rm -rf "$PD_RUNS/tsm_r${RB}_s1"
(while sleep 30; do nvidia-smi --query-gpu=memory.used --format=csv,noheader >> "$TMPDIR/mem.txt"; done) &
TDA_STOP_AT=$STOP "$PE_PY" tda.py train "$SPEC" 2>&1 | grep -E '^\{"step"|CKPT|SMOKE|Error|nan|inf' 
echo "PEAK_MEM $(sort -n "$TMPDIR/mem.txt" | tail -1)"
if [ "$MODE" = r3 ]; then
  TDA_AMP=fp16 "$PE_PY" tda.py depth "$W/runs/pdn_inj_n0_s1" "$TMPDIR/x.json" 3 | tail -1; python3 -c "import json;print('FP16_EVAL_OF_BF16_CKPT r3', json.load(open('$TMPDIR/x.json'))['nll_by_r']['3'], 'bf16 value 0.59036')"
fi
