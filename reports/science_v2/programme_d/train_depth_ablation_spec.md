# Training-depth ablation at 5M: R-LN-inj at r̄ ∈ {1, 2, 3, 6, 12, 32}, iso-parameter and iso-FLOP (spec)

**Written 2026-12-30 18:50 CET, Science (swart), before any data.** This is Plum's request (30 Dec, in the Science session): "an ablation between r = 1, 2, 3, 6, 12, 33, 100 for R-LN-inj, with the same parameter count once and with the same compute budget once."
- **Proposed host:** Prover-Euler on Euler RTX 4090s, as a bounded reactivation like the noise × injection 2×2. Plum confirms with the director.
- **Status:** exploratory and descriptive. Dev data only, no test sets.

## 1. Question

Every recurrent model we have trained used mean training depth r̄ = 3. All evidence that more loops do not help comes from **test-time** depth on those models. Probe 1 Part B, Programme D and the 2×2 never vary the **training** depth.
- The one exception is Pilot 2, which is warm-started at 21M with a r̄ 6 → 12 curriculum. It shows a within-model gain from loops (r = 6 beats r = 3 by about 0.01 nats/char), with search outcomes pending.
- **Question:** at fixed unique parameters, and separately at fixed training FLOPs, does a larger training depth give a better model? And does the gain come with a model that uses its extra loops?

## 2. Recipe (unchanged from Programme D / the 2×2 unless stated)

- **Code:** `scripts/train_tacgen.py` + `scripts/pd_tacgen.py` family `"pd": "inj"` (gated additive injection γ ⊙ h0, γ₀ = 0) and `scripts/pd_depth.py`. These are the byte copies already on Euler under `prover_euler/pd_noise/`, with σ = 0.
- **Model:** pre 1 / core 2 / coda 1, 5.07M parameters, data `mathlib_ds`, batch 64, lr 1e-3, `goal_max` 1,200, bf16 autocast, `compile`, one run per RTX 4090.
- **Training depth sampler:** the existing one, r ~ 1 + Poisson(r̄ − 1) capped at 2r̄. Only `loop.r` = r̄ changes. At r̄ = 1, r is always 1.
- **Backprop:** full backpropagation through all iterations.
  - If memory does not fit at large r̄, reduce the per-microbatch size with gradient accumulation (mathematically identical), and verify that with a parity check.
  - If r̄ = 32 is still infeasible, run it with truncated backprop through the last 8 iterations. Label it "r̄32-TBPTT8" and report that.

## 3. Arms (R-LN-inj; training seeds 1 and 2)

Expected block applications per step are 2 + 2·E[r]. These values are computed exactly under the capped sampler; "rel" is relative to r̄ = 3.

| r̄ | E[r] | blocks/step | rel. cost | **P (iso-param):** steps | **F (iso-FLOP):** steps | F warm-up |
|---|---|---|---|---|---|---|
| 1 | 1.000 | 4.00 | 0.503 | 30,000 | 59,663 | 1,000 |
| 2 | 1.977 | 5.95 | 0.748 | 30,000 | 40,087 | 1,000 |
| 3 | 2.978 | 7.96 | 1.000 | 30,000 (shared) | 30,000 (shared) | 1,000 |
| 6 | 5.992 | 13.98 | 1.758 | 30,000 | 17,067 | 1,000 |
| 12 | 11.999 | 26.00 | 3.268 | 30,000 | 9,179 | 918 |
| 32 | 32.000 | 66.00 | 8.297 | 30,000 | 3,616 | 362 |

- **P** keeps steps fixed, so compute grows with r̄. **F** keeps training FLOPs at the r̄ = 3 level.
- The cosine schedule runs over each run's own steps. F warm-up = min(1,000, 0.1 × steps), which changes only r̄ = 12 and r̄ = 32.
- **r̄ = 3 is shared:** the 2×2's INJ s1/s2 checkpoints, same recipe, hardware and σ = 0, are reused as is.
- **r̄ = 100 is excluded:** at P it costs about 25× an r̄ = 3 run per seed, and at F it gets about 1,200 steps. Revisit it only if the curve is still improving at r̄ = 32.

**Dense references** (same recipe, no loop, seeds 1 and 2):
- **D4, 30k steps:** iso-parameter with every R arm (5.07M). It is also nearly r̄ = 1's compute.
- **D8, 30k steps:** iso-FLOP with r̄ = 3 (8 block applications), with about 2× the parameters.
- **D4, 60k steps:** iso-FLOP with r̄ = 3 at equal parameters ("train the shallow model longer").

## 4. Measurement

For every checkpoint, `pd_depth.py` gives dev NLL per character on the trainer's 2,000-example dev subsample at test r ∈ {1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64}. Extend the r list; nothing else changes.

Report per arm and seed:
- NLL at r = r̄ (the trained mode);
- the best NLL and its argmin r;
- the FLOP multiple of that argmin relative to r = 3 inference;
- the relative step at the largest r;
- greedy agreement between r̄ and 2r̄ on 200 dev goals, as in the 2×2.

## 5. Readouts (descriptive; stated before data)

Seed spread from Pilot D: about 0.0007 nats/char for INJ at r = 3.
- **"Depth training helps, iso-param":**
  - some r̄ ≥ 6 in P has best NLL below r̄ = 3's best by more than 0.005 in both seeds;
  - and its argmin test r is ≥ 4, so the model actually uses the loops.
- **"Depth training helps, iso-FLOP":** the same condition for F, against both r̄ = 3 and the best dense iso-FLOP reference (D8, or D4-60k).
- **"Shallow is enough":** r̄ = 1 or 2 within 0.002 of r̄ = 3 (P or F). This flags that the loop buys nothing at 5M.
- **Also report** the full curves of best NLL against r̄ for P and F, and each arm's inference FLOPs at its argmin. A gain that needs 8× inference compute must later beat spending that compute on more search.
- **Search follow-up (not part of this request):** if either "helps" rule passes, Science proposes a verified-search check on swart's dev panel at matched inference FLOPs, under a separate approval.

## 6. Execution, caps and order

- **Projected cost** (4090, about 0.95 GPU-h per r̄ = 3 run of 30k steps):
  - per seed: P about 13.8 GPU-h, F about 4.8, dense about 2.4, so about 21 GPU-h;
  - **about 42 GPU-h** for 2 seeds, and about 1.3 core-h per run.
- **Caps:** ≤ 50 GPU-h, ≤ 80 core-h.
- **Wave 1:** seed 1, all 13 new runs plus sweeps. Measure, project, then run wave 2 (seed 2). If the projection exceeds the cap, drop P-r̄32 in seed 2 and report that.
- **Parity:** re-measure the 2×2's INJ s1 checkpoint with the extended r list. Its r = 3 value must match the 2×2 report exactly.
- **Reporting and rules:**
  - aggregates in the Prover-Euler STATUS, with the archive and Drive copy as for the 2×2;
  - standing Euler rules apply: Slurm only, bf16-capable GPUs only, no test sets;
  - re-park when done.
- **Science** writes the analysis and the January implication: whether to scale r̄ for 200M R-LN.

## 7. Director amendments (30 Dec 2026)

Approved with amendments A1–A6 in `reports/handoff/notes_from_director/2026-12-30_train_depth_ablation_euler.md`. These amendments take precedence over this spec where the two differ:

- A1: checkpoints every 5k steps, with dev NLL at r̄ and at 3; secondary readout is the best intermediate NLL.
- A2: fixed divergence guard, with one rerun allowed at lr 5e-4.
- A3: seed 2 launches as soon as the projections from wave 1 at 1k steps fit the cap.
- A4: conditional single-seed P-r̄100, cap +25 GPU-h.
- A5: RTX 4090 only.
- A6: additional reporting.
