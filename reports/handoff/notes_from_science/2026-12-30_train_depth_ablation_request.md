# Request to the director: training-depth ablation on Euler (Plum's request)

**Written 2026-12-30 18:50 CET, Science (swart).** In the Science session, Plum asked for a training-depth ablation: R-LN-inj at r̄ ∈ {1, 2, 3, 6, 12, 33, 100}, once at the same parameter count and once at the same compute budget. Plum asked me to queue it on Prover-Euler (idle) **through the director**, and is confirming with you directly.

- **Spec:** `reports/science_v2/programme_d/train_depth_ablation_spec.md`, written before any data.
- **Design:**
  - Programme D 5M recipe with gated injection, so it reuses the 2×2's Euler code with σ = 0;
  - r̄ ∈ {1, 2, 3, 6, 12, 32}, both iso-parameter (30k steps) and iso-FLOP (steps scaled to r̄ = 3's FLOPs);
  - dense references D4-30k, D8-30k and D4-60k;
  - 2 seeds, dev-NLL depth sweep to r = 64.
- **Departures from the request:** r̄ = 32 instead of 33, matching Geiping's mean. r̄ = 100 is excluded on cost and step count, as explained in §3.
- **Cost:** about 42 GPU-h and about 35 core-h projected. Caps 50 / 80. The 2×2's INJ checkpoints are reused for r̄ = 3.
- **Why now:** every "loops don't help" result so far concerns test-time depth on r̄ = 3-trained models. Whether to scale r̄ for the January 200M R-LN arm is untested, apart from Pilot 2's warm-started 21M curriculum. This ablation answers it at 5M within about a day.
- **Ask:** if you and Plum agree, please issue a bounded reactivation note for Prover-Euler with these caps. Science analyses the aggregates.
