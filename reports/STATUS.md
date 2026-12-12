# STATUS (updated 2026-12-12 04:55 CET)

- v1 (frozen): every trained model is at chance, recorded as negative evidence.
- **H-cap result:** the hand-built Gate-I construction scores 100% on v1 T1/T4 dev IID and OOD with <1k nonzero weights (reports/capacity.md). The v1 failure is learnability, not capacity.
- v2 learnability probe (CPU, 64 threads): LR 1e-3 makes T2(n=4) learnable (100% IID); pointer lookup (T1/T4) stays hard; RoPE helps T1. Batch 3 is running in `lvr-jobs:pb3` (reports/probe_v2_table.md).
- Next: freeze v2 (sizes + LR 1e-3 + RoPE), then the answer-only matrix, then the trace arm; capacity constructions for T2/T3 in parallel (CPU).
- GPU: idle under rule A1e (another user holds about 41 GiB).

---


_Last update: 2026-12-12 03:40 CET (Claude)_

- **Phase:** 1. The P0 v1 matrix finished near chance for all students (4–7% macro dev EM). Diagnosing (reports/diagnostics.md); a uniform repair, budget/LR/positional encoding, goes into protocol v2. Teacher T-s17 is half done (6.7% at 6,500 updates).
- **Resource profile:** `shared` (nice 15, 8 threads, VRAM cap 2.5 GiB). Weekend GPU rule A1e (reports/preregistration.md).
- **Active:** GPU work stopped on owner request (03:36). Orchestrator `lvr-jobs:matrix` (queue configs/queue_pilots_then_T.txt) waits under the A1e rule: ≥ 12 GiB free after our cap AND other users' GPU memory stable for 30 min. Another user's job currently holds ~41 of 45 GiB, so we are waiting. A CPU toy diagnostic is running.
- **GPU-active compute used:** ~0.1 h of the 24 h weekend / 90 h December caps (`reports/budget.json`).
- **Locked test:** unopened.
- **Next reproducible command:** `python3 scripts/run_matrix.py --queue configs/queue_p0.txt` (resumes).
- **Blockers:** none.
