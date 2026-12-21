# C0 interim status (2026-12-21 06:42 CET)

Operational check requested by the owner. **The chain is healthy and was left uninterrupted. No changes to C0.**

## Health

- **tmux:** `lvr-jobs:c0eval` is alive (pane PID 510146). The chain script (PID 510148) has run since 20 Dec 02:34.
- **Current step:** S3 run b on D8 seed 2. The gpucoord lock was acquired at 06:38. 32 m4_search shards are running.
- **GPU:** 99% utilization, 20.0 GB used, 32 compute processes, all ours.
- **Markers:** SV2_TPUT_DONE, SV2_LRSEL_DONE and SV2_TRAIN_DONE are present. **No** SV2_C0EVAL_FAILED and no
  tracebacks.
- **Budget:** 28.25 GPU-h logged + 0.7 unlogged = **28.95 of 36**.
  - The remaining 5 searches plus D8 s2 run b need ≈ 5.4 GPU-h, for a projected total of ≈ 34.4.
  - The guard (logged + 0.7 + 1.2 ≤ 36) should admit all of them, including the last R r = 2.
  - **ETA ≈ 12:00–12:30 CET**, followed by the automatic analysis (sv2_c0_analysis.py → c0_results.json).
- **Email:** reports were sent at 02:01, 03:00, 03:58, 04:56 and 05:55. Since 03:4x the subject prefix is
  [LVR-Claude-swart]. The local mail queue is empty, so postfix accepted every message and handed it to the relay
  mail.math.uzh.ch. Delivery past the relay cannot be verified from swart (the mail log is adm-only). If these did
  not arrive, check spam or filters for the new prefix. This file on GitHub is the authoritative record.

## Completed results (Lean-verified proofs on 710 dev theorems, harness v2, +auto; dev only)

Values in parentheses are partial counts from a running search.

| family | seed | pass@1 | S3 run a | R r = 6 | S3 run b | R r = 2 |
|---|---|---|---|---|---|---|
| D4 (5.07M) | s1 | 28 | 133 | — | 135 | — |
| D4 | s2 | 23 | 130 | — | 131 | — |
| D8 (10.0M) | s1 | 30 | 130 | — | 133 | — |
| D8 | s2 | 23 | 145 | — | (running) | — |
| R (5.07M unique, D8 FLOPs) | s1 | 24 | 129 | **116** | pending | pending |
| R | s2 | 25 | 136 | **113** | pending | pending |
| G4 (5.07M, structure mask) | s1 | 24 | **128** | — | pending | — |
| G4 | s2 | 27 | **127** | — | pending | — |

Descriptive means so far:
- **pass@1:** D4 25.5, D8 26.5, R 24.5, G4 25.5.
- **S3 run a:** D4 131.5, D8 137.5, R 132.5, G4 127.5.

**Recurrent depth sweep (gate iii):**
- R at r = 6 solved 116 / 113 (mean 114.5), against 129 / 136 (mean 132.5) at r̄ = 3 on the same checkpoints and
  first S3 run. That is **−18 on average**. Gate (iii) needs r = 6 to exceed r̄ by > 3 proofs, so it is on track to
  **fail**.
- Under the preregistration, R+V (learned halting) is then not built. R+V is unscheduled in any case.

These are descriptive counts only. The preregistered verdicts (gates i–iii, with 90% hierarchical-bootstrap
intervals and paired permutation tests) come from the analysis script after all searches finish, and are reported
unchanged.

## Remaining

S3 run b for D8 s2 (running), R s1 and s2, and G4 s1 and s2; then R at r = 2 for s1 and s2; then the analysis and
the final email.
