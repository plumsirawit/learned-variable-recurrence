# January follow-up list (Science, swart)

Maintained by Science (Fred). Each item records its source and whether it is approved. Nothing here runs without its stated approval.

| # | item | source | status | cost (estimate) | host / order |
|---|---|---|---|---|---|
| 1 | **D4 completion block** | Dante 31 Dec | **done 31 Dec** by the rev 4 successor, except F3 D4 Muon-warmdown s1 (occupancy stop at 25k); that run moves to item 4 | — | — |
| 2 | **Pilot A**, negative-aware tactic loss (`PA_negative_aware_loss_spec.md`) | director approval 0e5d62f0 | approved | about 4.6 GPU-h (6.6 with fallback), cap 10 GPU-h / 60 core-h | swart, after F1–F4 |
| 3 | 5M search check of P-r̄12 at r = 8 against R3 (training-depth ablation analysis §3) | Science proposal | **not recommended**; only if Dante asks | about 3 GPU-h, 25 core-h | swart |
| 4 | **Muon block:** lr 0.005 extension (the winner, 0.01, is at the grid low edge in both architectures) **plus** the missing F3 D4 Muon-warmdown s1 run | F3 analysis 31 Dec | **relevant only if Plum considers Muon for January** (F3: Muon −0.02 NLL in R and in 3/3 available D4 contrasts; frozen adoption rule incomplete) | about 1.6 GPU-h, about 3.2 core-h | one host, same pins/seeds, before the recipe freeze |
| 5 | Driver v2 full re-baseline (12 checkpoints) | Eagle check-in 63 | **done** (Eagle check-in 64); v2 is the January default | — | Euler |

**Runbook rule (Dante, 2026-12-31 14:05 CET):** size CPU caps from the measured **about 2 core-h per GPU-h** for `fo_jobs`-style runs (`OMP_NUM_THREADS=2` per job).
