# R-LN search check: does the NLL gain become verified solves? (preregistration, frozen 2026-12-21 22:57 CET)

**Authority:** the owner's 21 Dec autonomy authorization. Proposed in
reports/handoff/notes_from_science/2026-12-21_rln_nll_gain.md. There is no director guidance in git that conflicts
with it.

**Separate from earlier results:** this is a new question, separate from the archived depth direction
(lean_rln_stage1_report.md). It changes no earlier verdict.

**Data:** dev only, 710 dev theorems, harness v2. The Mathlib locked test, miniF2F-test and Track C reserves stay
closed.

## Question

Lean stage 1 found R-LN, C0's R plus a LayerNorm on the carried state, has dev NLL **0.5903**. That is lower than
C0's R (0.6028) and D8 (10M, 0.6048). **Does that gain show up in verified dev solves at the trained depth (r̄ = 3)?**

## Runs (4 searches, GPU alone, via gpucoord; C0's exact S3 settings)

| run | details |
|---|---|
| R-LN seeds 1 and 2 × search runs a and b | tags rln_s3a, rln_s3b |
| settings | EXTRA='"reexpand": 2.0'; NSH = 32, STATES = prefix, GUARD = true; 120 s clock, max 32 expansions, k = 8 (scripts/p2_dev.sh) |

**Comparison:** C0's existing s3a and s3b runs of R, D8 and D4 (the same design: 2 seeds × 2 runs). No C0 rerun.

**Preflight:** one tiny shard (about 5 theorems), counted in the cost.

## Measures (scripts/rln_search_analyze.py, frozen with this file)

- **S3@all:** solves per family, mean over 2 seeds × 2 runs. C0: R 130.5, D8 133.75, D4 132.25.
- **Per-seed means.**
- **Expansion-matched:** solves within 16 and 24 expansions.
- **Cost:** mean expansions, clock-cut fraction.
- **Noise reference:** C0 run-to-run differences on the same checkpoint (R: 1 and 9; D8: 3 and 18; D4: 2 and 1).

## Decision rules (exploratory; 2 seeds; noise is large)

| rule | test | holds if |
|---|---|---|
| **Q1 (primary)** the NLL gain transfers | R-LN − C0 R, per seed (mean of runs a and b) | mean ≥ +3 solves and both seeds ≥ 0 |
| **Q2 (descriptive)** R-LN vs D8 | R-LN − D8 | report both "≥ −3" (C0 gate (ii) form) and "≥ +3" |

**Not decided here:** C0's family verdicts.

## What follows

| outcome | next step |
|---|---|
| Q1 holds | recommend carried-state normalization as the default for any recurrent arm in C1, via notes_from_science, for the director and the owner. No further runs from me without director direction |
| Q1 fails | record that a dev NLL gain of about 0.013 at 5M does not transfer to verified solves, which is consistent with C0. Stop |

## Budget

- **Projected:** 4 × about 1.0 GPU-h (C0's R S3 searches) + preflight ≈ 4.2 GPU-h.
- **Hard stop:** 5.0 GPU-h. The chain checks the budget before each search.
- **Timing:** about 4.5 h of wall time, ending before the 22 Dec reservation ends.
