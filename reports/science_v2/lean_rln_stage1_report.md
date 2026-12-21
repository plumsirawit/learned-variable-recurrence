# Lean stage 1: R with a normalized carried state, results (2026-12-21 22:55 CET)

**References:**
- Preregistration: lean_rln_stage1_prereg.md (frozen a2ef626; amendment 1 3f4a9bc, made before any outcome).
- Data: lean_rln_stage1_results.json.
- Code: scripts/lean_rln_stage1*.sh, lean_rln_stage1_analyze.py, sv2_r_depth_diag.py.

**Data:** dev only (2,000 dev examples, teacher-forced). No search. All test sets closed.

**Cost:**

| | GPU-h | CPU core-h |
|---|---|---|
| stage 1 | **2.01** (one ticket, 20:45–22:45, 2 runs) | ≈ 4 (diagnostics) |
| pilot programme total | 1.85 + 2.01 = 3.86 | 6.2 cumulative |

No failures.

## Verdict: go rule fails (G1, G2), so stage 2 is not run and the depth direction is archived for Lean

| rule | requirement | seed 1 | seed 2 | C0 R (s1 / s2) | holds? |
|---|---|---|---|---|---|
| **G1** depth helps or is neutral | NLL(6) − NLL(3) ≤ 0, or argmin ≥ 6 | +0.0223, argmin 3 | +0.0207, argmin 3 | +0.0136 / +0.0161 | **no** |
| **G2** carried state converges | mean relative step, iterations 9–12, ≤ 0.04 | 0.071 | 0.073 | 0.076 / 0.083 | **no** |
| **G3** no in-distribution cost | mean NLL(3) ≤ 0.6078 | 0.5923 | 0.5882 | 0.6048 / 0.6008 | **yes** (mean 0.5902) |

By the frozen stop rule: stage 2 (search) is not run (its draft preregistration is marked not run). The
depth-extrapolation direction is archived for Lean.

## NLL by test depth (dev, per character)

| r | 1 | 2 | **3** | 4 | 6 | 8 | 12 |
|---|---|---|---|---|---|---|---|
| R-LN s1 | 0.638 | 0.598 | **0.592** | 0.595 | 0.615 | 0.649 | 0.780 |
| R-LN s2 | 0.631 | 0.592 | **0.588** | 0.591 | 0.609 | 0.642 | 0.776 |
| C0 R s1 | 0.645 | 0.609 | **0.605** | 0.607 | 0.618 | 0.634 | 0.686 |
| C0 R s2 | 0.640 | 0.604 | **0.601** | 0.604 | 0.617 | 0.635 | 0.700 |

**Effect by depth:**
- R-LN is better than C0's R at every r ≤ 6.
- **It degrades faster beyond the training depths.** NLL(12) − NLL(3) is +0.188 vs +0.08–0.10 for C0's R.
- Normalization removed the norm drift but not the depth dependence. The NLL minimum stays pinned at the mean
  training depth (r̄ = 3).

## Dynamics: no fixed point; steady rotation instead of norm growth

**Norm:** the carried state's norm is fixed by the LayerNorm, ≈ 28.

**Steady drift, not convergence:** it keeps moving at a nearly constant angle.
- Relative step 0.075 → 0.068 over iterations 9–12. Cosine to the previous iterate ≈ 0.997, about 4° per iteration.
- The 2-step change is about 2 × the 1-step change, so the drift is in a consistent direction, not an oscillation.

**Core output before the LN:** the norm *shrinks* slightly (51 → 35), so the core is not amplifying. It simply has no
attractor.

**The synthetic contrast:** in the synthetic isolation, LN arms converged to an exact fixed point (step → 0) and
extrapolated perfectly. **The mechanism did not transfer.** Normalization bounds the state but does not create
convergence in this Lean policy model.

**Interpretation (hypothesis):**
- The synthetic task has a natural endpoint: once information has propagated across the input, further updates
  change nothing, so a fixed point is the learned solution.
- Next-tactic prediction trained with random depth r ~ 1 + Poisson(2) has no such endpoint. The core learns an
  iteration-indexed computation calibrated to depths 1–6, and keeps rotating beyond them.
- What would be needed is an explicit pressure toward convergence (a fixed-point or contraction objective, or
  deep-equilibrium-style training). That is a different mechanism from the one tested, and not authorized here.

## Side finding (exploratory, not preregistered as primary): a better 5M model in distribution

| model | dev NLL at r̄ = 3 (s1 / s2), mean |
|---|---|
| **R-LN** (5.07M, R's compute) | 0.5923 / 0.5882, **0.5903** |
| C0 R | 0.6028 |
| C0 D8 (10.0M dense) | 0.6048 |

- The carried LN is +640 parameters and otherwise a free change.
- It is **−0.0125 vs C0 R and −0.0145 vs D8**, consistent in both seeds.
- The between-seed spread is ≈ 0.004.

**What it does not show:** whether this translates into verified solves.
- In C0, NLL gaps of this size did not move S3 much: D8 vs D4 was −0.013 NLL for +1.5 solves.
- Testing it would need a new search experiment: R-LN at r = 3, 2 seeds, ≈ 2.1 GPU-h.
- **Not run.** The frozen stop rule ties stage 2 to the depth go rule, and this is a new question. It is raised for
  the director and the owner in reports/handoff/notes_from_science/2026-12-21_rln_nll_gain.md.

## Scope

- 5M, char-level next-tactic NLL, dev only, 2 seeds, one recipe (C0's).
- The depth result is a negative for this mechanism in this setting. It is not a statement about recurrent depth in
  general or at larger scale.
