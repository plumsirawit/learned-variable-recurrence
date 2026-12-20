#!/bin/bash
set -eu
umask 077
export DROOT=/tmp/lvr-spongn/track-d
cd "$DROOT/repo"
export LVR_COORD=/tmp/lvr-spongn/coordination
test -f "$LVR_COORD/READY"
echo "de56965046ecef897f2e55e23ac0bba5dc1771c02aa09a37d1822ebb4f880065  $LVR_COORD/gpucoord.py" | sha256sum -c -
export HF_HUB_OFFLINE=1 HF_HOME="$DROOT/hf" XDG_CACHE_HOME="$DROOT/cache" TORCH_HOME="$DROOT/torch"
export PYTHONDONTWRITEBYTECODE=1 TOKENIZERS_PARALLELISM=false OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python3 -c 'from track_d.control import start; start()'
# E19 priority. Submit only after draw 2's first turn has fully released the lock.
if [ "${1:-}" = cutoff-RL-draw2 ] && test -e "$DROOT/priority-density"; then
  for seed in 17 29; do
    if ! test -s "$DROOT/density/$seed.done"; then
      bash track_d/queue.sh "density-$seed" >> "$DROOT/density-$seed.log" 2>&1
      test -s "$DROOT/density/$seed.done"
    fi
  done
  python3 -c 'from track_d.control import start; start()'
fi
if test -e "$DROOT/priority-pretrain"; then
  case "${1:-}" in
    cutoff-RL-draw3) bash track_d/pretrain_series.sh tune >> "$DROOT/pretrain-series.log" 2>&1 ;;
    cutoff-Distill-draw3) bash track_d/pretrain_series.sh confirm >> "$DROOT/pretrain-series.log" 2>&1 ;;
  esac
fi
if test -e "$DROOT/priority-transfer" && [ "${1:-}" = cutoff-Distill-draw4 ]; then
  bash track_d/transfer_series.sh >> "$DROOT/transfer-series.log" 2>&1
fi
# Optional E14 priority interleave. The preceding reference ticket has returned.
if [ "${1:-}" = wide-J ] && [ -e "$DROOT/priority-capacity" ] && ! test -e "$DROOT/capacity/started"; then
  mkdir -p "$DROOT/capacity"
  touch "$DROOT/capacity/started"
  if ! bash track_d/capacity_series.sh >> "$DROOT/capacity-series.log" 2>&1; then
    echo 'E14 interrupted. Preserve checkpoints and inspect its logs.' >> "$DROOT/capacity-series.log"
  fi
  python3 -c 'from track_d.control import start; start()'
fi
if [ "${1:-}" = cutoff-Distill-restart ] && [ -e "$DROOT/priority-capacity" ] && ! test -e "$DROOT/capacity/v1-started"; then
  touch "$DROOT/capacity/v1-started"
  if ! bash track_d/corpus_series.sh >> "$DROOT/corpus-series.log" 2>&1; then
    echo "E14b interrupted" >> "$DROOT/corpus-series.log"
  fi
  python3 -c "from track_d.control import start; start()"
fi
# One bounded follow-up between completed D0 turns, without holding a ticket.
if [ "${1:-}" = cutoff-Distill-continue ] && test -e "$DROOT/priority-capacity" && ! test -e "$DROOT/capacity/alternate-started"; then
  touch "$DROOT/capacity/alternate-started"
  left=$(THREADS=1 CORES=30 bash track_d/cpu.sh track_d.capacity remaining)
  if [ "$left" -ge 1800 ] && test -s "$DROOT/capacity-v1-large-29-10/summary.json"; then
    if ! bash track_d/queue.sh capacity-alternate-pair >> "$DROOT/capacity-alternate-pair.log" 2>&1; then
      echo 'Alternate pair interrupted' >> "$DROOT/capacity-series.log"
    fi
  fi
  python3 -c 'from track_d.control import start; start()'
fi
if [ "${1:-}" = cutoff-RL-continue ] && test -e "$DROOT/priority-capacity" && ! test -e "$DROOT/capacity/draws-started"; then
  touch "$DROOT/capacity/draws-started"
  left=$(THREADS=1 CORES=30 bash track_d/cpu.sh track_d.capacity remaining)
  if [ "$left" -ge 1000 ] && test -s "$DROOT/capacity-compute-29-10/summary.json"; then
    if ! bash track_d/queue.sh capacity-draws >> "$DROOT/capacity-draws.log" 2>&1; then
      echo 'Sampling interrupted' >> "$DROOT/capacity-series.log"
    fi
  fi
  python3 -c 'from track_d.control import start; start()'
fi
if test -e "$DROOT/priority-recovery" && [ "${1:-}" = cutoff-RL-draw4 ]; then
  for turn in 1 2 3; do
    if ! test -s "$DROOT/recovery/$turn.json"; then
      bash track_d/queue.sh "recovery-$turn" >> "$DROOT/recovery-$turn.log" 2>&1
    fi
    test -s "$DROOT/recovery/$turn.json"
  done
  THREADS=2 CORES=12-13 /usr/bin/time -v bash track_d/cpu.sh track_d.recovery report >> "$DROOT/recovery-report.log" 2>&1
  python3 -c 'from track_d.control import start; start()'
fi
if test -e "$DROOT/priority-recoverydet" && [ "${1:-}" = restart-29 ]; then
  for turn in 1 2 3; do
    if ! test -s "$DROOT/recoverydet/$turn.json"; then
      bash track_d/queue.sh "recoverydet-$turn" >> "$DROOT/recoverydet-$turn.log" 2>&1
    fi
    test -s "$DROOT/recoverydet/$turn.json"
  done
  TRACK_D_DETERMINISTIC=1 THREADS=2 CORES=12-13 /usr/bin/time -v bash track_d/cpu.sh track_d.recovery report >> "$DROOT/recoverydet-report.log" 2>&1
  python3 -c 'from track_d.control import start; start()'
fi
module=track_d.mixed
job="d0-${1:-mixed}"
case "${1:-mixed}" in
  extra|mixed) hours=0.65 ;;
  long|valid-Distill|valid-RL) hours=1.0 ;;
  T|J|wide-T|wide-J) hours=1.5; module=track_d.gpu_fit; job="d1-char-$1" ;;
  cutoff-Distill-draw[5-9]|cutoff-RL-draw[5-9]|cutoff-Distill-draw[12][0-9]|cutoff-RL-draw[12][0-9]|cutoff-Distill-draw3[012]|cutoff-RL-draw3[012])
    hours=1.0; module=track_d.cutoff_run; job="d0-depth-${1#cutoff-}"
    export LEAN_NUM_THREADS=1 PYTORCH_ALLOC_CONF=expandable_segments:True ;;
  cutoff-Distill-draw[234]|cutoff-RL-draw[234]) hours=1.0; module=track_d.cutoff_run; export LEAN_NUM_THREADS=1 ;;
  cutoff-Distill-restart|cutoff-Distill-continue|cutoff-RL-continue|cutoff-RL-restart) hours=1.0; module=track_d.cutoff_run; export LEAN_NUM_THREADS=1 ;;
  terminal) hours=0.5; module=track_d.terminal_fit; job=d1-e13-fit ;;
  recoverydet-[123]) hours=0.05; module=track_d.recovery; job="d1-medium-$1"
    export TRACK_D_DETERMINISTIC=1 CUBLAS_WORKSPACE_CONFIG=:4096:8 ;;
  recovery-[123]) hours=0.05; module=track_d.recovery; job="d1-medium-$1" ;;
  obligation-pilot-29|obligation-large-29|obligation-large-41|obligation-pilot-41) hours=0.4; module=track_d.obligation_fit; job="d1-medium-$1" ;;
  fresh-pilot-29|fresh-large-29|fresh-pilot-41|fresh-large-41) hours=0.10; module=track_d.fresh_draw; job="d1-medium-$1" ;;
  tailfit-pilot-29|tailfit-pilot-41) hours=0.22; module=track_d.tail_fit; job="d1-medium-$1" ;;
  tailfit-large-29|tailfit-large-41) hours=0.37; module=track_d.tail_fit; job="d1-medium-$1" ;;
  longfit-pilot-29-compact|longfit-pilot-29-broad|longfit-pilot-41-compact|longfit-pilot-41-broad) hours=0.42; module=track_d.long_fit; job="d1-medium-$1" ;;
  longfit-large-29-compact|longfit-large-29-broad|longfit-large-41-compact|longfit-large-41-broad) hours=0.80; module=track_d.long_fit; job="d1-medium-$1" ;;
  kernel-pilot-29|kernel-pilot-41|kernel-large-29|kernel-large-41) hours=0.5; module=track_d.kernel_fit; job="d1-medium-$1" ;;
  policy-pilot-29|policy-large-29|policy-large-41|policy-pilot-41) hours=0.3; module=track_d.policy_fit; job="d1-medium-$1" ;;
  rescore-pilot-29|rescore-large-29|rescore-large-41|rescore-pilot-41) hours=0.3; module=track_d.policy_score; job="d1-medium-$1" ;;
  labelfit-pilot-29|labelfit-pilot-41|labelfit-large-29|labelfit-large-41|labeldraw-pilot-29|labeldraw-pilot-41|labeldraw-large-29|labeldraw-large-41) hours=0.16; module=track_d.label_fit; job="d1-medium-$1" ;;
  typedraw-pilot-29|typedraw-large-29|typedraw-large-41|typedraw-pilot-41) hours=0.16; module=track_d.type_draw; job="d1-medium-$1" ;;
  typefit-pilot-29|typefit-large-29|typefit-large-41|typefit-pilot-41) hours=0.16; module=track_d.type_adapt; job="d1-medium-$1" ;;
  contextfit-pilot-29|contextfit-large-29|contextfit-large-41|contextfit-pilot-41) hours=0.16; module=track_d.context_adapt; job="d1-medium-$1" ;;
  contextdraw-pilot-29-[01]|contextdraw-large-29-[01]|contextdraw-large-41-[01]|contextdraw-pilot-41-[01]) hours=0.16; module=track_d.context_draws; job="d1-medium-$1" ;;
  defer-pilot-29-compact-[012]|defer-pilot-29-broad-[012]|defer-pilot-41-compact-[012]|defer-pilot-41-broad-[012]|defer-large-29-compact-[012]|defer-large-29-broad-[012]|defer-large-41-compact-[012]|defer-large-41-broad-[012]) hours=0.16; module=track_d.deferred_draw; job="d1-medium-$1" ;;
  tree-pilot-29-[12]|tree-large-29-[12]|tree-large-41-[12]|tree-pilot-41-[12]) hours=0.16; module=track_d.search_draw; job="d1-medium-$1" ;;
  repeatcheck-29|repeatcheck-41) hours=0.3; module=track_d.repeat_check; job="d1-medium-$1" ;;
  curricula-29-[01]|curricula-41-[01]) hours=0.5; module=track_d.curriculum_draws; job="d1-medium-$1" ;;
  restart-29|restart-41) hours=0.5; module=track_d.restart_decode; job="d1-medium-$1" ;;
  joint-pilot-29|joint-pilot-41|joint-large-pair-29|joint-large-pair-41|joint-large-repeat-29|joint-large-repeat-41|joint-pilot-long-29|joint-pilot-long-41)
    hours=0.5; module=track_d.joint_fit; job="d1-medium-$1" ;;
  transfer-tune|transfer-confirm) hours=0.5; module=track_d.transfer; job="d1-medium-$1" ;;
  pretrain-tune[36]|pretrain-confirm29|pretrain-confirm41|pretrain-reference) hours=0.5; module=track_d.pretrain; job="d1-medium-$1" ;;
  density-17|density-29) hours=0.5; module=track_d.density_fit; job="d1-e19-$1" ;;
  recipe-pilot|recipe-large) hours=0.5; module=track_d.recipe_fit; job="d1-e14-$1" ;;
  capacity-draws) hours=0.3; module=track_d.sampling; job=d1-e14-draws ;;
  capacity-alternate-pair|capacity-v1|capacity-v1-paired|capacity-large|capacity-compute|capacity-paired|capacity-more-large|capacity-more-reference) hours=1.0; module=track_d.capacity; job="d1-e14-$1" ;;
  repeat) hours=0.5; module=track_d.repeat_fit; job=d1-e12-repeat ;;
  novel-S17|novel-S29|novel-B) hours=0.6; module=track_d.novel_generate; job="d1-e15-$1" ;;
  supply) hours=1.0; module=track_d.supply_generate; job=d1-e11-supply ;;
  decode) hours=0.5; module=track_d.decode; job=d1-e9-decode ;;
  fit) hours=1.0; module=track_d.gpu_fit; job=d1-context ;;
  *) exit 1 ;;
esac
case "$job" in
  d1-e19-*|d1-medium-*)
    left=$(THREADS=1 CORES=30 bash track_d/cpu.sh track_d.capacity remaining)
    if test "$left" -lt 180; then echo "Insufficient medium-scale budget" >&2; exit 2; fi ;;
esac
python3 -m track_d.idle
exec taskset -c 30-33 python3 "$LVR_COORD/gpucoord.py" run --agent codex --name "$job" --hours "$hours" --isolated --sentinel-dir "$PWD" -- "$DROOT/env/bin/python" -u -m "$module" "${1:-mixed}"
