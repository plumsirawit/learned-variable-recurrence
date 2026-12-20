# Migration: ribeiro → swart (2026-12-20 01:49 CET)

## What carries over by itself
- The home directory is on NFS (nfshome.math.uzh.ch, 3 GB quota, ~1.2 GB free). The repo
  (~/Documents/learned-variable-recurrence) and Claude's memory (~/.claude) are the same on swart.
- Everything is committed and pushed to origin/main.

## What does not: /tmp/lvr-spongn is local to ribeiro (~85 GB)
Copy it to the **same path** on swart, so absolute paths in configs and scripts keep working. Run on swart:

    mkdir -p /tmp/lvr-spongn && chmod 700 /tmp/lvr-spongn
    rsync -a --info=progress2 \
      --exclude=models --exclude=pipcache --exclude=venv_vllm --exclude=track-d \
      ribeiro:/tmp/lvr-spongn/ /tmp/lvr-spongn/

That is about 25 GB. Check free space in swart's /tmp first.

| Path | Size | Action |
|---|---|---|
| runs*, rtok, premises, mathlib_ds, traces, td_ref, coordination, … | 9.3 GB | copy (hard or slow to reproduce) |
| backups/ | 7.4 GB | copy (latest: lvr-20261219.tar.gz, sha256 a15e8df9…) |
| lean/, elan/ (Lean 4.37-rc2 + built Mathlib + REPL) | 4.9 GB | copy (rebuild with setup_lean.sh takes hours) |
| venv/ | 3.6 GB | copy; rebuild if swart's OS, Python or CUDA driver differs |
| models/ (Goedel-Prover-V2-8B) | 30 GB | skip (download again only if B2 is rerun) |
| pipcache/, venv_vllm/ | 9 GB | skip (rebuildable) |
| track-d/ | 20 GB | skip; Codex's, Codex moves it if needed |

## State at the move
- ribeiro chains stopped by PID at 2026-12-20 01:49 CET, with no Claude ticket pending in gpucoord. Codex's jobs were not touched.
- **Done:** R-tok stage 2 (R = 3), S3 (R = 2; reports/prover/s3_reexpand_protocol.md), Science v2 Phase A draft
  and C0 design/code (reports/science_v2/).
- **Partial:** B1-E14 dev searches, 1 of 8 done (runs_p2/dev_sv2_e14/auto_td_wide-T-10). The remaining 7 need the
  Track D checkpoints (/tmp/lvr-spongn/track-d/<name>/last.pt) on the new machine.
- **Not started:** C0 throughput (configs/sv2_c0_tput.jsonl), then C0 lr selection (configs/sv2_c0_lrsel.jsonl).
  Chains: scripts/sv2_c0_tput.sh, scripts/sv2_b1_e14.sh.
- C1 (joint-scaling grid) still awaits the owner's approval.

## First steps on swart (before queuing any GPU job)
1. nvidia-smi: which GPU, memory, other users. Update the coordination protocol with the owner and Codex: is the
   GPU shared, and is gpucoord.py (copied with coordination/) still the lock? The ribeiro lock does not extend to swart.
2. Lean: run a REPL smoke test (ELAN_HOME, XDG_CACHE_HOME as in setup_lean.sh).
3. venv: import torch and check torch.cuda.is_available(). Run a CPU bf16 smoke test and one tiny m4_search shard
   (GPU-job preflight rule).
4. tmux session lvr-jobs on swart. Resume the loop from reports/STATUS.md.
