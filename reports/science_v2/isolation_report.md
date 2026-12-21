# Normalization × supervision isolation: results and recommendation (2026-12-21 20:31 CET)

**References:**
- Preregistration: isolation_prereg.md (frozen in 6393898).
- Data: isolation_results.json.
- Code: scripts/dn_isolation.py, dn_isolation_chain.sh.
- Earlier verdicts unchanged: the pilot (mixed or negative, ceiling) and the interface follow-up (null).

**Data:** dev only (C-ADD synthetic).

**Cost:**

| scope | GPU-h | CPU core-h |
|---|---|---|
| this isolation (one ticket, 20:00–20:31, 12 runs plus evaluation) | **0.51** | |
| follow-up + isolation | 1.29 of the 1.5 authorized | |
| whole pilot programme | **1.85 of 6** | **1.06 of 48** |

No runs failed, no steps were non-finite, and nothing was retried.

## Result: normalizing the carried state is what keeps depth stable; per-iteration supervision is not

**Primary stratum:** paired carry / no-carry decoys at n = 16 and n = 20 that need **more updates than the maximum
training depth (6)**, i.e. k ≥ 12 (710 items). EM by update, seeds 17 / 18 / 19:

| arm (carried state, loss) | 4 | 6 | 8 | 12 | 16 | 32 |
|---|---|---|---|---|---|---|
| **ln-all** (LN, every update) | 50 | 63 | 89.7 | **100 / 100 / 100** | 100 | **100** |
| **ln-fin** (LN, final only) | 50 | 63 | 89.7 | **100 / 100 / 100** | 100 | **100** |
| **raw-fin** (raw, final only; = C0's R recipe) | 50 | 53 | 66 | 84 / 90 / 83 | 93 / 96 / 86 | 96 / 99 / 86 |
| **raw-all** (raw, every update) | 50 | 31 | 44 | 43 / 49 / 44 | **43 / 50 / 43** | 42 / 50 / 44 |

Within the trained depth (n = 16, items needing ≤ 6 updates), **all four arms are exact** (≥ 99.6% at 6 updates).
The arms differ **only in depth extrapolation.**

**Preregistered decisions** (EM at 16 updates; mean; ≥ 2 of 3 seeds positive; 90% paired-item bootstrap):

| rule | contrast | mean [90% CI], per seed | holds? |
|---|---|---|---|
| **I1** normalization (with every-update loss) | ln-all − raw-all | **+54.6** [52.0, 57.2]; +57.3 / +50.0 / +56.6 | **yes** |
| **I1** normalization (with final-only loss) | ln-fin − raw-fin | +8.5 [7.5, 9.7]; +6.8 / +4.4 / +14.5 | no (below the 10-pt threshold; positive in 3/3 seeds) |
| **I2** per-iteration supervision (LN) | ln-all − ln-fin | 0.0 | no |
| **I2** per-iteration supervision (raw) | raw-all − raw-fin | **−46.1** [−48.5, −43.5] | no; it **hurts** |
| **I3** stable to 32 updates | EM32 − EM16 | ln: 0.0; raw-all −1.0 to +0.3; raw-fin +0.3 to +2.8 | yes, all arms |

## What the four arms show

1. **With a normalized carried state, depth extrapolation is exact and stable regardless of supervision.**
   - Both LN arms reach 100% by 12 updates (twice the maximum trained depth) and stay there at 32.
   - Identical in all seeds.
   - The memory norm settles at about 21–23. A fixed point.
2. **With a raw (unnormalized) carried state, the state drifts without bound.** The memory norm grows almost
   linearly:

   | arm | norm at update 1 | at update 32 |
   |---|---|---|
   | raw-all | ≈ 620 | ≈ 48,000 |
   | raw-fin | ≈ 460 | ≈ 32,000 |

   This is the C0 R signature. The output head's LayerNorm reads only the direction, so the readout survives the
   growing norm to some degree.
3. **Raw + final-only loss (C0's recipe) extrapolates partially and unevenly.**
   - 86–99% at 32 updates, depending on the seed.
   - About 90% at 16 updates on n = 20.
   - Normalization adds +8.5 pts and removes the seed variance.
4. **Raw + every-update loss fails depth extrapolation outright.** It is stuck at about 45%, below the 50% default
   guess, from 6 updates on, and never recovers.
   - **Plausible mechanism (hypothesis):** per-update answer supervision makes every iterate commit to an answer.
     With an additive, unnormalized state, the early commitment (the local "carry" guess) accumulates and dominates.
     Information that arrives later cannot override it.
   - Normalizing the state at every update keeps earlier commitments revisable.
   - Supporting evidence: the curve itself (31% at 6 updates, then flat) and the identical in-depth performance.
     This is not tested causally here.

## Interpretation (scoped)

- **The transferable mechanism isolated by this series** (pilot → follow-up → isolation) is to **normalize the
  recurrent carried state before it re-enters the shared block**. It is what keeps iterated depth stable and
  extrapolating. In this setting the following do **not** decide it:
  - the denoising curriculum (pilot, follow-up);
  - the candidate's form: simplex, raw or RMS (follow-up);
  - per-iteration answer supervision (this isolation). That is necessary in neither arm and harmful without
    normalization.
- **Mapping to C0's R:** its core iterates an unnormalized pre-LN residual stream, supervised only at the final
  depth. That is the synthetic raw-fin arm, which is the arm with C0's drift signature: norm growing linearly with no
  fixed point (r_depth_diagnostics.md).
  - In the synthetic task, raw-fin still extrapolates partially. In C0 extra depth hurt.
  - The difference may come from scale, task, or the much larger iterate drift relative to signal.
  - The mapping is **a hypothesis to test, not a result**.
- **Scope:** synthetic, local, aligned task, about 2M parameters, 3 seeds, one recipe. Nothing here establishes
  Lean, large-Transformer or real-reasoning performance.

## Recommendation: yes, one targeted Lean test (needs new authorization)

By the preregistered rule (I1 holds), the mechanism deserves a **single, targeted Lean investigation**.

**The test:** retrain C0's R with exactly one change: **LayerNorm the carried residual state between core
iterations.** Same 5.07M parameters, data, lr (1e-3), random-depth recipe, 30k steps and 2 seeds as C0.

**Stage 1 (cheap, decisive, no search), about 2.5 GPU-h:**
- Train 2 seeds.
- Measure teacher-forced dev NLL at r ∈ {1, …, 12} with scripts/sv2_r_depth_diag.py, on the same 2,000 examples, plus
  the norm and step dynamics.
- **Go if:**
  - the NLL minimum moves to r ≥ 6, or NLL at r = 6 is ≤ NLL at r = 3 (C0 R: +0.014);
  - the norm stops growing;
  - NLL at r̄ = 3 is no worse than C0 R by more than 0.005.

**Stage 2 (only if stage 1 passes), about 3.5 GPU-h:**
- Dev S3 search at r ∈ {3, 6} for both seeds, with **expansion-matched** budgets alongside the standard clock.
- Report against C0's R and D8 under C0's preregistered gate (iii).

**Total ≤ 6 GPU-h.** Dev only; the Mathlib locked test, miniF2F-test and Track C reserves stay closed.

**Stop rules:**
- If stage 1 fails, archive the direction for Lean with this synthetic result as the scoped finding.
- If stage 2 shows no depth gain at matched expansions, report it as a negative and archive.

**Alternatives not recommended now:**
- adding per-iteration readout losses to R (the isolation says this is not the active ingredient, and harmful
  without normalization);
- denoising curricula;
- interface changes.
