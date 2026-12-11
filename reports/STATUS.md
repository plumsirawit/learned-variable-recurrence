# STATUS — LVR autoresearch

_Last update: 2026-12-12 00:15 CET (Claude, tmux session `lvr`)_

- **Phase:** 1 (P0 matrix, seed 17), running. Phase 0 is complete: tests pass, the benchmark is frozen, the overfit check passed, throughput is measured and the preregistration is frozen (b0a26c8).
- **Resource profile:** `shared` (other users present): nice 15, 8 threads, VRAM cap 6 GiB (peak observed 1.8 GiB). Guard in `lvr:guard`.
- **Active:** orchestrator `lvr:matrix`, queue `configs/queue_p0.txt` (U, I-F, II-F, III-F, I-A, II-A, III-A, T). Each student takes about 3–15 min; the teacher up to about 25 min.
- **GPU-active compute used:** ~0.1 h of the 24 h weekend / 90 h December caps (`reports/budget.json`).
- **Locked test:** unopened.
- **Next reproducible command:** `python3 scripts/run_matrix.py --queue configs/queue_p0.txt` (resumes).
- **Blockers:** none.
