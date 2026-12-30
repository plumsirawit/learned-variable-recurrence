#!/bin/bash
# Amendment 2 pipeline smoke on RTX 2080 Ti (11 GB), fp16 + GradScaler. Accumulation parity: r-bar 3 seed 1 for 400
# steps with apps_per_mb 8 (default) and 4 (the trainer's own micro-batching: same batch, whole-batch token-sum
# normalisation), dev NLL every 200 (A1 log). r-bar 32 seed 1 (P schedule) 400 steps at apps_per_mb 4. Peak memory.
#SBATCH -A ls_math
#SBATCH --job-name=pe-tda2sm
#SBATCH --gpus=rtx_2080_ti:1
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=20g
#SBATCH --time=04:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
W="$PE_ROOT/work/pdn"; export PD_DS="$W/ds" PD_RUNS="$W/tsmoke" PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OMP_NUM_THREADS=2
mkdir -p "$PD_RUNS"; cp "$W/runs/vocab.json" "$PD_RUNS/"; cd "$PE_CODE/pd_fp16"
echo "DEVICE $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader) job=$SLURM_JOB_ID"
S(){ echo "{\"seed\": 1, \"track\": \"auto\", \"steps\": 30000, \"bs\": 64, \"warmup\": 1000, \"eval_every\": 200, \"goal_max\": 1200, \"device\": \"cuda\", \"threads\": 2, \"vram_frac\": 0.95, \"loop\": {\"pre\": 1, \"core\": 2, \"coda\": 1, \"r\": $1, \"ln\": true}, \"pd\": \"inj\", \"lr\": 0.001, \"name\": \"$2\", \"compile\": true, \"amp\": \"fp16\", \"apps_per_mb\": $3}"; }
for cfg in "3 t2_r3_a8 8" "3 t2_r3_a4 4" "32 t2_r32_a4 4"; do set -- $cfg; rm -rf "$PD_RUNS/$2"; : > "$TMPDIR/mem.txt"
  (while sleep 10; do nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits >> "$TMPDIR/mem.txt"; done) & MP=$!
  T0=$(date +%s); set +e; TDA_STOP_AT=400 "$PE_PY" tda.py train "$(S $1 $2 $3)" > "$TMPDIR/$2.log" 2>&1; rc=$?; set -e; kill $MP
  echo "RUN $2 rc=$rc wall=$(( $(date +%s)-T0 ))s peak_mem_MiB=$(sort -n "$TMPDIR/mem.txt" | tail -1)"; grep -E 'CKPT|^\{"step"|OutOfMemory|nan' "$TMPDIR/$2.log" | cut -c1-220
done
