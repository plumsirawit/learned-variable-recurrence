#!/bin/bash
# January pretraining run with Slurm chaining (Eigen's runner-prep note 2.4). Each link runs jtrain.py --resume with
# --max-minutes = RUN_MINUTES - 25, then resubmits itself (same nodes/time) until the run log shows "done".
#   RUN_NODES=1 RUN_MINUTES=7140 sbatch --nodes=$RUN_NODES --time=$RUN_MINUTES --export=ALL,PE_CODE,RUN_NODES,RUN_MINUTES \
#     jan_run.sbatch --name R-LN-inj-s1 --run-root ... (all jtrain args; --resume is added here)
#SBATCH -A ls_math
#SBATCH --job-name=pe-janrun
#SBATCH --ntasks-per-node=1
#SBATCH --gpus-per-node=rtx_4090:2
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=12g
#SBATCH --tmp=40g
: "${RUN_NODES:?}" "${RUN_MINUTES:?}"; CHAIN_N=${CHAIN_N:-0}; CHAIN_MAX=${CHAIN_MAX:-12}
NAME=""; RR=""; prev=""
for a in "$@"; do [ "$prev" = "--name" ] && NAME=$a; [ "$prev" = "--run-root" ] && RR=$a; prev=$a; done
echo "JANRUN link=$CHAIN_N job=$SLURM_JOB_ID nodes=$SLURM_JOB_NODELIST name=$NAME $(date -Is)"
srun --kill-on-bad-exit=1 "$PE_CODE/jobs/jan_node.sh" "$PE_CODE/jan/jtrain.py" "$@" --resume --max-minutes $((RUN_MINUTES - ${CHAIN_MARGIN:-25}))
rc=$?
if grep -q '"event": "done"' "$RR/$NAME/log.jsonl" 2>/dev/null; then echo "JANRUN_DONE $NAME"; exit 0; fi
if [ $rc -ne 0 ]; then echo "JANRUN_FAILED rc=$rc (not resubmitting)"; exit $rc; fi
if [ "$CHAIN_N" -ge "$CHAIN_MAX" ]; then echo "JANRUN_CHAIN_MAX"; exit 4; fi
nj=$(CHAIN_N=$((CHAIN_N + 1)) sbatch --parsable --nodes="$RUN_NODES" --time="$RUN_MINUTES" --job-name="$SLURM_JOB_NAME" \
     --export=ALL,PE_CODE,RUN_NODES,RUN_MINUTES,CHAIN_N,CHAIN_MAX,CHAIN_MARGIN -o "$(dirname "$(scontrol show job $SLURM_JOB_ID | grep -oP 'StdOut=\K\S+')")/janrun_${NAME}_%j.log" \
     "$PE_CODE/jobs/jan_run.sbatch" "$@")
echo "JANRUN_RESUBMITTED $nj"
