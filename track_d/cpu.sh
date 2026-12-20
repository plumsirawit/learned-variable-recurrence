#!/bin/bash
set -eu
umask 077
export DROOT=/tmp/lvr-spongn/track-d
cd "$DROOT/repo"
export CUDA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1 HF_HOME="$DROOT/hf" XDG_CACHE_HOME="$DROOT/cache" TORCH_HOME="$DROOT/torch"
export PYTHONDONTWRITEBYTECODE=1 TOKENIZERS_PARALLELISM=false LEAN_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=${THREADS:-8} MKL_NUM_THREADS=${THREADS:-8}
# Inference retains the original affinity and numerical thread count.
# The measured profile applies only to single-threaded verifier subprocesses.
case "${1:-}" in
  track_d.deferred_tree|track_d.branch_audit|track_d.search_lean|track_d.search_tree|track_d.pretrain_eval|track_d.transfer_eval|track_d.joint_eval|track_d.restarts|track_d.action_support|track_d.local_retrieval|track_d.premise_groups|track_d.repeat_check|track_d.local_audit|track_d.local_supply|track_d.group_supply|track_d.kernel_actions|track_d.kernel_transitions|track_d.state_retrieval|track_d.label_check|track_d.type_draw|track_d.context_check|track_d.context_diagnostics|track_d.supply_confirm|track_d.policy_panel|track_d.policy_confirm|track_d.prospective|track_d.fresh_verify|track_d.fresh_panel|track_d.postlude_supply|track_d.tail_eval|track_d.dense_boundary|track_d.long_eval|track_d.obligation_eval|track_d.kernel_eval)
    if test -s "$DROOT/lean-throughput/profile.json"; then export LVR_D_CPU_POOL=1; fi ;;
esac
exec nice -n 10 taskset -c "${CORES:-8-15}" "$DROOT/env/bin/python" -u -m "$@"
