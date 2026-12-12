# STATUS — LVR autoresearch

_Last update: 2026-12-12 02:45 CET (Claude)_

- **Phase:** 1. The P0 v1 matrix finished near chance for all students (4–7% macro dev EM). Diagnosing (reports/diagnostics.md); a uniform repair, budget/LR/positional encoding, goes into protocol v2. Teacher T-s17 is half done (6.7% at 6,500 updates).
- **Resource profile:** `shared` (other users present): nice 15, 8 threads, VRAM cap 6 GiB (peak observed 1.8 GiB). Guard in `lvr:guard`.
- **Active:** orchestrator deferring since 01:29, because another user's job leaves only 4.7 GiB VRAM free (< 12 GiB reserve). Pilot queue (configs/queue_pilot_v2.txt) starts automatically after it. CPU toy diagnostics running.
- **GPU-active compute used:** ~0.1 h of the 24 h weekend / 90 h December caps (`reports/budget.json`).
- **Locked test:** unopened.
- **Next reproducible command:** `python3 scripts/run_matrix.py --queue configs/queue_p0.txt` (resumes).
- **Blockers:** none.
