#!/bin/bash
# Noise x injection 2x2 cell (director note 2026-12-30_noise_injection_2x2_euler.md): train one Programme D 5M spec on
# one RTX 4090 (all cells on the same GPU type), then pd_depth.py (r = 1..16) and the greedy-agreement diagnostic.
#   sbatch --export=ALL,CELL=<rln|inj>,SIGMA=<0|0.1|0.3>,SEED=<1|2> pdn_cell.sbatch
# Spec = Pilot D's (configs/lean_rln_stage1.jsonl / scripts/pd_pilot_chain.sh) + noise_sigma; vram_frac 0.9 (memory cap
# only: Pilot D's 0.3/0.45 were fractions of a larger card).
#SBATCH -A ls_math
#SBATCH --job-name=pe-pdncell
#SBATCH --gpus=rtx_4090:1
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=20g
#SBATCH --time=10:00:00
source "$PE_CODE/jobs/pe_common.sh"; pe_py
: "${CELL:?}" "${SIGMA:?}" "${SEED:?}"
W="$PE_ROOT/work/pdn"; export PD_DS="$W/ds" PD_RUNS="$W/runs" PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OMP_NUM_THREADS=2
NAME="pdn_${CELL}_n${SIGMA}_s${SEED}"; PD=""; [ "$CELL" = inj ] && PD=', "pd": "inj"'
SPEC="{\"seed\": $SEED, \"track\": \"auto\", \"steps\": 30000, \"bs\": 64, \"warmup\": 1000, \"eval_every\": 5000, \"goal_max\": 1200, \"device\": \"cuda\", \"threads\": 2, \"vram_frac\": 0.9, \"loop\": {\"pre\": 1, \"core\": 2, \"coda\": 1, \"r\": 3, \"ln\": true}$PD, \"lr\": 0.001, \"name\": \"$NAME\", \"compile\": true, \"noise_sigma\": $SIGMA}"
echo "DEVICE $(nvidia-smi --query-gpu=name --format=csv,noheader) job=$SLURM_JOB_ID"; echo "SPEC $SPEC"
cd "$PE_CODE/pd_noise"
[ -e "$PD_RUNS/$NAME/weights.pt" ] || "$PE_PY" pd_noise.py train "$SPEC" > "$W/$NAME.train.log" 2>&1
tail -2 "$W/$NAME.train.log"
"$PE_PY" pd_noise.py depth "$PD_RUNS/$NAME" "$W/depth_$NAME.json" --device cuda > "$W/depth_$NAME.log" 2>&1; tail -1 "$W/depth_$NAME.log"
"$PE_PY" pd_noise.py greedy "$PD_RUNS/$NAME" "$W/greedy_$NAME.json" > "$W/greedy_$NAME.log" 2>&1; tail -1 "$W/greedy_$NAME.log"
chmod 600 "$W"/*.json "$W"/*.log 2>/dev/null || true
