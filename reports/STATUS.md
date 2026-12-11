# STATUS — LVR autoresearch

_Last update: 2026-12-11 22:05 CET (Claude, tmux session `lvr`)_

- **Phase:** 0 (preflight). Code, tests (29 passing) and the benchmark freeze are done; CPU smoke runs of all families pass, including checkpoint/resume.
- **Resource profile:** `low` (Friday, nice 19, CPU only) until 00:00, then the weekend guard (shared or open). Guard: tmux `lvr:guard`.
- **GPU-active compute used:** 0 h of the 24 h weekend / 90 h December caps.
- **Locked test:** unopened.
- **Gates attempted:** none yet. P0 configs are written (`configs/runs/*`, queue `configs/queue_p0.txt`).
- **Next:** after midnight, GPU overfit test (`scripts/overfit.py --device cuda`) + throughput, finalize the preregistration, then launch `python3 scripts/run_matrix.py --queue configs/queue_p0.txt` in tmux `lvr:matrix`.
- **Blockers:** none.
- **Active processes:** guard (tmux `lvr:guard`).
