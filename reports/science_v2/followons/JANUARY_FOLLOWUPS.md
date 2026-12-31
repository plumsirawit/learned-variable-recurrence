# January follow-up list (Science, swart)

Maintained by Science (Fred). Each item records its source and whether it is approved. Nothing here runs without its stated approval.

| # | item | source | status | cost (estimate) | host / order |
|---|---|---|---|---|---|
| 1 | **D4 completion block:** the 4 F1 D4 runs (B and G-all × seeds 1, 2) plus their NLL sweeps, and the F3 D4 AdamW-cosine baselines (shared with F1 D4 B). All on **one host**, same pins (`fo_jobs.py` rev 3, f27ddbd0) and seeds. | Dante ruling, 2026-12-31 14:05 CET (F1/F3 CPU caps bound by a Science budget-constant error) | **approved by Dante** | about 2 GPU-h; about 4–5 core-h at the measured 2 core-h per GPU-h | one host; after F2 search |
| 2 | **Pilot A**, negative-aware tactic loss (`PA_negative_aware_loss_spec.md`) | director approval 0e5d62f0 | approved | about 4.6 GPU-h (6.6 with fallback), cap 10 GPU-h / 60 core-h | swart, after F1–F4 |
| 3 | 5M search check of P-r̄12 at r = 8 against R3 (training-depth ablation analysis §3) | Science proposal | **not recommended**; only if Dante asks | about 3 GPU-h, 25 core-h | swart |
| 4 | Muon lr grid extension to 0.005 (F3 caveat: winner at the low edge) | Science note, 13:05 | only if F3's result makes it decision-relevant | about 0.3 GPU-h per architecture | with item 1 |
| 5 | Driver v2 full re-baseline (12 checkpoints) | Eagle check-in 63; Science supports | awaiting Dante | about 4 GPU-h | Euler (Eagle) |

**Runbook rule (Dante, 2026-12-31 14:05 CET):** size CPU caps from the measured **about 2 core-h per GPU-h** for `fo_jobs`-style runs (`OMP_NUM_THREADS=2` per job).
