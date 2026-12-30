#!/bin/bash
# Training-depth ablation arm on one GPU (Amendment 2: fp16 autocast + GradScaler on every GPU; GPU chosen at
# submission, recorded per run; apps_per_mb 4 on every arm = the trainer's own micro-batching, parity-checked): train (A1 checkpoints + A2 guard via tda.py), on A2 stop one rerun
# at lr 5e-4 ("lrhalf"), then the extended depth sweep and greedy agreement r-bar vs 2 r-bar.
#   sbatch --export=ALL,ARM=<P|F|D>,RB=<r-bar or 0>,L=<dense depth>,STEPS=,WU=,SEED=,TAG=<name> tda_cell.sbatch
#SBATCH -A ls_math
#SBATCH --job-name=pe-tda
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=8g
#SBATCH --tmp=20g
source "$PE_CODE/jobs/pe_common.sh"; pe_py
: "${ARM:?}" "${RB:?}" "${STEPS:?}" "${WU:?}" "${SEED:?}" "${TAG:?}"
W="$PE_ROOT/work/pdn"; export PD_DS="$W/ds" PD_RUNS="$W/runs" PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True OMP_NUM_THREADS=2
echo "DEVICE $(nvidia-smi --query-gpu=name --format=csv,noheader) job=$SLURM_JOB_ID host=$(hostname)"
if [ "$RB" = 0 ]; then FAM="\"L\": ${L:?},"; else FAM="\"loop\": {\"pre\": 1, \"core\": 2, \"coda\": 1, \"r\": $RB, \"ln\": true}, \"pd\": \"inj\","; fi
spec(){ echo "{\"seed\": $SEED, \"track\": \"auto\", \"steps\": $STEPS, \"bs\": 64, \"warmup\": $WU, \"eval_every\": 5000, \"goal_max\": 1200, \"device\": \"cuda\", \"threads\": 2, \"vram_frac\": 0.95, $FAM \"lr\": $1, \"name\": \"$2\", \"compile\": true, \"amp\": \"fp16\", \"apps_per_mb\": 4, \"a2_ref\": \"$W/runs/pdn_inj_n0_s$SEED/log.jsonl\"}"; }
cd "$PE_CODE/pd_fp16"; NAME="$TAG"
if [ ! -e "$PD_RUNS/$NAME/weights.pt" ]; then
  echo "SPEC $(spec 0.001 $NAME)"; set +e; "$PE_PY" tda.py train "$(spec 0.001 $NAME)" > "$W/$NAME.train.log" 2>&1; rc=$?; set -e
  if [ $rc = 3 ]; then echo "A2_STOP $NAME -> lrhalf"; NAME="${TAG}_lrhalf"; "$PE_PY" tda.py train "$(spec 0.0005 $NAME)" > "$W/$NAME.train.log" 2>&1 || { echo "LRHALF_FAILED rc=$?"; exit 1; }
  elif [ $rc != 0 ]; then echo "TRAIN_FAILED rc=$rc"; tail -5 "$W/$NAME.train.log"; exit 1; fi
fi
grep CKPT "$W/$NAME.train.log" | tail -2
RL=${RLIST:-1,2,3,4,6,8,12,16,24,32,48,64}
"$PE_PY" tda.py depth "$PD_RUNS/$NAME" "$W/tda_depth_$NAME.json" $RL > "$W/tda_depth_$NAME.log" 2>&1; tail -1 "$W/tda_depth_$NAME.log"
[ "$RB" != 0 ] && { "$PE_PY" tda.py greedy "$PD_RUNS/$NAME" "$W/tda_greedy_$NAME.json" $RB $((2*RB)) > "$W/tda_greedy_$NAME.log" 2>&1; tail -1 "$W/tda_greedy_$NAME.log"; }
chmod 600 "$W"/tda_* 2>/dev/null || true; echo "ARM_DONE $NAME"
