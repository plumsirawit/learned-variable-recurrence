# Recurrent-state noise × input injection: 2×2 depth test on Euler (Prover-Euler)

30 December 2026, 06:50 CET. Director, on Plum's request ("set up noise test… four groups").

**Question.** Does Gaussian noise in the recurrent state during training let a recurrent model *gain* from extra test-time loops, alone or with input injection? Programme D (5M, 24 Dec) showed that injection removes depth degradation but gives no depth gain. Probe 1 Part B showed that the Programme C checkpoints (no injection, no noise) are flat or worse beyond r = 3. Exploratory and descriptive: no confirmatory claim, dev data only.

## Design

The Programme D 5M recipe is unchanged: `scripts/pd_tacgen.py` / `train_tacgen.py`, pre 1 / core 2 / coda 1, r̄ = 3 with the existing randomised-depth sampler, 30,000 steps, batch 64, warm-up 1,000, lr 1e-3, `goal_max` 1,200, bf16 autocast. Retrain **all** cells on the same Euler hardware so the 2×2 is internally matched. The RLN and INJ cells also replicate Pilot D on new hardware.

| cell | injection | noise σ (training only) |
|---|---|---|
| RLN | no | 0 |
| RLN+N0.1, RLN+N0.3 | no | 0.1, 0.3 |
| INJ | yes | 0 |
| INJ+N0.1, INJ+N0.3 | yes | 0.1, 0.3 |

Seeds 1 and 2: 12 runs.

**Noise definition.** Only in `model.train()`, after each loop iteration's `loop_ln`, the carried state becomes `x ← x + σ · rms(x).detach() · ε`, with ε ~ N(0, I) drawn fresh for each iteration and token. The RMS is per token over d. Nothing changes at evaluation. For INJ the anchor `h0` stays clean. Add this as a new `pd` option or flag. Do not change the existing `mom` / `inj` paths. Add a unit check: with σ = 0 the output is bit-identical to the current code at a fixed seed.

**Measurement.** Run `scripts/pd_depth.py` on each checkpoint, giving dev NLL per character at r ∈ {1, 2, 3, 4, 6, 8, 12, 16} on the trainer's 2,000-example dev subsample, as in Pilot D. Report per cell and seed:
- NLL(3);
- the best NLL and its r;
- **gain G = NLL(3) − min over r ∈ {4…16} of NLL(r)**, positive meaning extra loops help;
- degradation D(8, 12, 16), as in Pilot D;
- the relative-step diagnostic at r = 16, if it is cheap.

**Readout rules (descriptive).**
- **Parity check:** RLN and INJ seed 1 reproduce Pilot D within 0.01 nats/char at r = 3, and INJ D(8, 12, 16) < 0.02. If not, report the hardware or data difference. The 2×2 stays valid because it is internally matched.
- **Noise "helps depth"** if a noise cell has G ≥ 0.005 in both seeds and its best NLL is ≤ its no-noise twin's best NLL + 0.002.
- **Guard:** NLL(3) no worse than the no-noise twin by more than 0.01.
- If any noise cell passes, Science proposes a bounded verified-search check for January. Not now.

## Execution

- **Host:** Prover-Euler, as a bounded reactivation like Probe 1 Part B. Use **bf16-capable GPUs only** (Ampere or newer, e.g. RTX 3090/4090 or PRO 6000). Not the 2080 Ti: there is no bf16 on Turing.
- **Order:** wave 1 is seed 1 for all six cells plus its sweep, then the parity check, then wave 2 (seed 2).
- **Caps:** ≤ 36 GPU-h and ≤ 100 core-h in total. Measure the first run's step rate and project the total before wave 2. If the projection exceeds the cap, drop the σ = 0.3 cells in seed 2 and say so.
- **Reporting:** aggregates in `reports/` on the prover-euler branch; checkpoints archived and copied to `gdrive:lvr-prover-artifacts/`. Re-park when done.
- **Rules:** standing rules apply. Slurm only, never on the login node. Don't touch Codex Euler's checkouts or jobs, or Plum's `m35-*` / `vn-*` jobs. No test sets.

**Science (swart)** reads the result and gives a short opinion, including whether to carry noise into the January recipe. Ribeiro, as the January recommender, gets the outcome via Science and the Director.
