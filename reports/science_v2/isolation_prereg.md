# Normalization × supervision isolation: preregistration (frozen 2026-12-21 20:00 CET)

**Authorization:** owner, 21 Dec 2026, after the interface follow-up (7879783). Budget: the remaining ~0.72 GPU-h of
the follow-up's 1.5 GPU-h (pilot total ≤ 6), plus existing CPU.

**Earlier verdicts unchanged:** the pilot (mixed or negative, ceiling) and the follow-up (null on interface and
curriculum).

**Code:** scripts/dn_isolation.py, which imports dn_pilot.py and dn_followup.py unchanged. **Configs:**
configs/dn_isolation.jsonl. **Data:** dev only; the follow-up's pinned panels (sha256 935d142a…62e7).

## Question

The follow-up found every arm exact and stable. Every arm in it shared two features that C0's R lacks:
- (a) the carried state is normalized before re-entry;
- (b) every iteration is supervised toward the final answer.

**Which of the two, if either, is necessary for stable depth extrapolation?**

## Design: 2 × 2 × seeds 17, 18, 19 (12 runs)

**Single carried channel:** no candidate feedback (z = 0 every update), so memory is the only state passed between
updates, like C0's residual stream. The observation is pure noise (plain training). Both are justified by the
follow-up's null results for the interface and the curriculum.

| factor | level 1 | level 2 |
|---|---|---|
| carried-state normalization | **ln:** h' = LN_h(x) | **raw:** h' = x (unnormalized residual, as in C0's R) |
| supervision | **all:** cross-entropy at every update, averaged | **fin:** only at the final update (as in C0's R) |

**Training depth:** K ~ U{2..6} per step, with the same sequence in every arm (C0: 1 + Poisson(2) capped at 6).

**Everything else is the follow-up's recipe:**
- local Conv1d, J = 2, d = 416;
- 20k steps, bs 256, AdamW 1e-3, clip 1.0;
- paired-decoy training mixture;
- per-seed initialization and data, paired across arms.

Steps with a non-finite loss or gradient are skipped and counted.

**Smoke test (CPU, tiny batch):**
- all four arms fit;
- raw memory norm grows from 75 to about 1,220 over 16 updates; ln stays at 20.4.

## Evaluation

- **Reads:** blind, one fixed noise stream per item, read at 1, 2, 4, 6, 8, 12, 16, 32 updates.
- **Primary stratum:** paired decoys at n = 16 and n = 20 whose required updates (⌈(k+1)/2⌉ + 1) **exceed the
  maximum training depth of 6**, i.e. k ≥ 12. These need depth extrapolation, not just length extrapolation.
- **Also reported:**
  - EM on items within the trained depth;
  - stability (correct at the required update and still at 32; EM32 − EM16);
  - memory norm by update;
  - all sizes and seeds.

**Not included (scoped out):** the perturbation and bypass checks, since there is a single channel and no candidate.

## Decision rules (exploratory; 3 seeds; primary stratum; EM at 16 updates; mean, with ≥ 2 of 3 seeds positive)

| rule | test, within each level of the other factor | holds if |
|---|---|---|
| **I1** normalization matters | ln − raw | ≥ 10 pts |
| **I2** per-iteration supervision matters | all − fin | ≥ 10 pts |
| **I3** stable to 32 updates, per arm | EM32 − EM16 | ≥ −2 pts |

**Predictions** (not criteria):
- ln-all is exact and stable, reproducing the follow-up;
- raw-fin drifts and fails beyond depth 6, reproducing C0;
- the off-diagonal arms decide which factor carries the effect.

## Recommendation rule (what a Lean test would follow)

| outcome | Lean test it would justify |
|---|---|
| I1 holds | retrain C0's R with LN applied to the carried state between core iterations |
| I2 holds | retrain R with a coda readout loss at every iteration |
| both hold | both changes |

Any such test is about 5–6 GPU-h, needs **new authorization**, uses dev only with expansion-matched search budgets,
and keeps the test sets closed. If neither holds, the transferable mechanism is not isolated, and I will recommend
archiving the direction.

## Limitations (stated in advance)

- Synthetic, local, aligned task, about 2M parameters. Nothing here establishes Lean or large-model performance.
- Fixed recipe, no tuning. A raw arm that is untrainable under this recipe is reported as such, not rescued.

## Budget

- **Projected:** 12 runs, 6 concurrent, plus evaluation ≈ 0.55 GPU-h, from the follow-up's measured 0.78 GPU-h for
  18 runs.
- **Hard stop:** at the remaining 0.72 GPU-h.
