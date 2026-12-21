# Lean stage 1: C0's R with a normalized carried state (preregistration, frozen 2026-12-21 20:45 CET)

**Authorization:** owner, 21 Dec 2026: stage 1 only. Stage 2 (search) needs a separate go-ahead under this file's go
rule plus owner confirmation.

**Motivation:** the synthetic isolation (isolation_report.md, 340bcc5). Normalizing the carried state made depth
extrapolation exact and stable. C0's R carries an unnormalized residual stream, and its norm grows linearly with
depth (r_depth_diagnostics.md).

**C0 verdicts unchanged.** This is a new, separate exploratory test.

**Data:** dev only. The Mathlib locked test, miniF2F-test and Track C reserves stay closed. No search in stage 1.

## The single change

**R-LN** = C0's R recipe with one change: a LayerNorm applied to the carried residual state after every core pass,
including the last, before re-entry or the coda.
- Set with "loop": {..., "ln": true} in scripts/train_tacgen.py.
- +640 parameters: 5,072,960 vs 5,072,320.

**Everything else is identical to C0's R** (configs/lean_rln_stage1.jsonl, copied from C0's R seed-2 config):

| setting | value |
|---|---|
| architecture | prelude 1 + shared core 2 × r + coda 1, r̄ = 3 |
| training depth | random, r ~ 1 + Poisson(2), capped at 6 |
| training | char-level, 30k steps, bs 64, warmup 1000, lr 1e-3 (C0's R choice), goal_max 1200 |
| data | same data and order per seed |
| compile | per-block compile |
| seeds | 1 and 2 (same as C0's R) |

**Checks before freezing (CPU):**
- C0's R checkpoints load and run unchanged when  is off.
- The new LayerNorm receives gradient.
- Depths 1–12 run.

## Measurements (as for C0's R; scripts/sv2_r_depth_diag.py, extended to apply the carried LN)

- **NLL:** teacher-forced dev NLL per character at r ∈ {1, …, 12} on the same 2,000 dev examples, both seeds.
- **Sanity check:** the r = 3 value must reproduce the training-logged dev NLL, up to bf16 vs fp32.
- **Dynamics:** relative step and 2-step change, and the norm of the carried state per iteration.
- **Strata:** NLL by depth for D4-NLL terciles (scripts/sv2_r_depth_analysis.py logic), reported descriptively.

## Go rule for stage 2 (all three must hold)

| rule | requirement | C0's R reference |
|---|---|---|
| **G1** depth helps or is neutral | in **both** seeds, NLL(r = 6) ≤ NLL(r = 3), or the NLL minimum is at r ≥ 6 | +0.014 and +0.016 |
| **G2** the carried state converges (amended, see below) | mean relative step ‖h_t − h_{t−1}‖/‖h_{t−1}‖ over iterations 9–12 ≤ 0.04, in both seeds | 0.076 / 0.083 (no convergence) |
| **G3** no in-distribution cost | mean NLL at r̄ = 3 ≤ 0.6078, i.e. C0's R mean (0.6028) + 0.005 | 0.6028 |

- **If all hold:** recommend stage 2 (dev S3 at r ∈ {3, 6}, expansion-matched budgets, about 3.5 GPU-h) for the
  owner's approval.
- **If any fails:** archive the direction for Lean, with the synthetic result as the scoped finding.

## Budget and stops

- **Projected:** about 2.0–2.5 GPU-h. One gpucoord ticket with 2 concurrent runs on the otherwise idle GPU. C0's R
  seed 2 took 2.8 h of wall time while sharing the GPU 4 ways.
- **Diagnostics:** on CPU, about 1 core-h.
- **Hard stop:** if the ticket passes **3.0 GPU-h** before both runs finish, they are stopped (by PID) and reported as
  inconclusive. No extension without owner review.
- **Order:** commit this file → train → diagnostics → apply the go rule → report.

## Amendment 1 (2026-12-21 20:48 CET, during training; no outcome seen)

- **Original G2 is vacuous.** It asked for carried-state norm growth ≤ 10% from iteration 6 to 12. Once the carried
  state is LayerNormed, its norm is fixed by construction, so the test can never fail.
- **Replacement G2 tests convergence to a fixed point.** It uses the relative step of the carried state, which the
  diagnostics already measure:
  - required: mean over iterations 9–12 ≤ 0.04 in both seeds;
  - C0's R: 0.076 / 0.083;
  - the threshold is about half of C0's value.
- **New descriptive measurement:** the norm of the core output *before* the carried LayerNorm, per iteration. The
  diagnostics log it as norm_pre_carried_ln.
- **Commit timing:** these changes were committed about 15 minutes into training, before any checkpoint or
  evaluation existed.
