# Migration: ribeiro → swart (2026-12-20 01:49 CET)

## Decision (owner, 20 Dec ~02:00): ribeiro becomes Codex's alone; owner + Claude move to swart
- The ribeiro GPU and CPU become Track D's. Claude queues no more work on ribeiro.
- **Leave /tmp/lvr-spongn on ribeiro in place.** Codex runs as the same Unix user and uses coordination/,
  track-d/ and possibly lean/ and venv/. Copy from it; delete nothing.
- On swart we are the only agent (unless the owner says otherwise), so the 35/65 share gate and ok_to_queue() do
  not apply there. Chains still go through a local gpucoord lock for STOP/PAUSE and bookkeeping (other users of
  swart: check nvidia-smi).
- Science ↔ engineering coordination continues through GitHub: handoff files on main, and periodic fetches of
  track-d-engineering. The coordination/notes.md board on ribeiro is no longer shared with us.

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

Then copy only the 8 Track D E14 checkpoints the B1-E14 searches read (read-only, ~2.3 GB):

    for n in wide-T-10 capacity-large-17-10 capacity-reference-29-10 capacity-large-29-10 \
             wide-T-3 capacity-large-17-3 capacity-reference-29-3 capacity-large-29-3; do
      mkdir -p /tmp/lvr-spongn/track-d/$n
      rsync -a ribeiro:/tmp/lvr-spongn/track-d/$n/last.pt /tmp/lvr-spongn/track-d/$n/
    done

That is about 27 GB in all. Check free space in swart's /tmp first.

| Path | Size | Action |
|---|---|---|
| runs*, rtok, premises, mathlib_ds, traces, td_ref, coordination, … | 9.3 GB | copy (hard or slow to reproduce) |
| backups/ | 7.4 GB | copy (latest: lvr-20261219.tar.gz, sha256 a15e8df9…) |
| lean/, elan/ (Lean 4.37-rc2 + built Mathlib + REPL) | 4.9 GB | copy (rebuild with setup_lean.sh takes hours) |
| venv/ | 3.6 GB | copy; rebuild if swart's OS, Python or CUDA driver differs |
| models/ (Goedel-Prover-V2-8B) | 30 GB | skip (download again only if B2 is rerun) |
| pipcache/, venv_vllm/ | 9 GB | skip (rebuildable) |
| track-d/ | 20 GB | skip, except the 8 E14 checkpoints above (Codex's; read-only) |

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
1. nvidia-smi: which GPU, how much memory, other users. Reset coordination/ on swart to a fresh local lock (do not
   reuse ribeiro's usage.jsonl share history) and relax the share gate in the chains.
2. Lean: run a REPL smoke test (ELAN_HOME, XDG_CACHE_HOME as in setup_lean.sh).
3. venv: import torch and check torch.cuda.is_available(). Run a CPU bf16 smoke test and one tiny m4_search shard
   (GPU-job preflight rule).
4. tmux session lvr-jobs on swart. Resume the loop from reports/STATUS.md.

## Arrival check on swart (2026-12-20 01:54 CET)
- The repo is clean and in sync with origin/main. Memory is present (NFS home).
- /tmp/lvr-spongn is 25 GB, matching the planned copy.
  - Per-directory sizes match ribeiro (runs_m4 1.1G, runs_p2 49M, premises 1.9G, lean 3.4G, venv 3.6G, backups 7.4G, …).
  - Backups lvr-20261218/19 pass sha256 -c.
  - S3, R-tok and E14 run dirs are complete (710 results per policy, DONE present).
- venv: Python 3.12.3, torch 2.15.0+cu132, CUDA available (L40S).
- Lean REPL + import Mathlib: OK. A CPU m4_search shard with policy rtok_C_lr0.001 (prefix states, +auto) ran with rc 0.
- coordination/ on swart: ribeiro history moved to coordination/ribeiro_archive/; targets reset to science-only.
- **Missing:** the 8 Track D E14 checkpoints (/tmp/lvr-spongn/track-d/*/last.pt). These are needed for the
  remaining 7 B1-E14 searches. Swart cannot ssh to ribeiro (no key), so they must be copied from the ribeiro side
  or via the owner.
- Intentionally not copied: models/ (Goedel 8B), pipcache/, venv_vllm/. Also not copied: the stray /tmp copy of
  setup_lean.sh (the repo has scripts/setup_lean.sh).
- **Swart GPU is shared with another user:** a training process of another account has run for ~29 h, using 16.7 GB
  and 100% utilization. About 29 GB is free. Wall-clock search results on swart are therefore not isolated, and
  they are not comparable with ribeiro timings until this is resolved with the owner.
