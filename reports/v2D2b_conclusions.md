# v2-D2b conclusions: supervision ladder for braid-monoid rewriting

Completed 2026-12-14 19:15 CET: 42/42 runs on GPU. Tables: `reports/v2D/results_d2b.md`.
Preregistration: `reports/preregistration_v2D2b.md`. Body S4 (1.95M), heads P (policy, the environment
applies the action) and W (writer, the network writes the next word). The verifier checks every step; the
distance d is never shown to the expert-iteration loop.

## Verdicts

| | criterion | result | verdict |
|---|---|---|---|
| H7a | T(128)+ST − T(128) ≥ 10 at n12 d6, both heads | P 97.7 vs 61.3; W 94.3 vs 44.1 | **PASS** |
| H7b | T(1024)+ST within 5 of full imitation, n12 d10/12/16 | P 68.6 vs 81.0; W 70.8 vs 78.0 | **FAIL** |
| H7c | k = 0 policy ≥ 50 at n12 d6 | 28.2 (seeds: 1, 84, 0) | **FAIL**; W 0.0 as predicted |
| H7d | `solve` − `opt` ≤ 5 at n12 d10 in every +ST arm | 0.0–3.7 | **PASS** |
| H7e | T(1024)+ST − T(1024) ≥ 5 at n12 d16, both heads | P 46.5 vs 32.7; W 50.4 vs 25.9 | **PASS** |

## Answers to the two questions in the review

### 1. How much does expert iteration reduce the demonstrations needed?

Optimal-proof rate `opt` (%), P head; the W head behaves alike:

| traced instances k (traced pairs) | T only: d6 / d10 / d16 | T + verified ST: d6 / d10 / d16 |
|---|---|---|
| 16 (65) | 3.1 / 0.3 / 0.0 | 92.5 / 58.5 / 19.0 |
| 128 (557) | 61.3 / 25.1 / 5.9 | 97.7 / 80.5 / 37.1 |
| 1024 (4,537) | 95.7 / 74.4 / 32.7 | 98.7 / 84.5 / 46.5 |
| full imitation (≈ 2M pairs, fresh) | 99.9 / 93.9 / 60.9 | — |

- **About 8× fewer demonstrations at every proof length.** T(128)+ST beats T(1024) at d6, d10 and d16
  for P, and for W (94.3/76.9/39.3 vs 91.3/68.0/25.9).
- **At least 64× fewer within the training distribution for P.** T(16)+ST, with 65 traced pairs, reaches
  92.5% at d6, close to T(1024)'s 95.7%.
- **Full imitation is still better on long proofs** (H7b fails). Fresh traced instances in every batch (about
  2M pairs) beat 4.5k traced pairs plus 450k verified self-generated pairs by 7–12 points at d ≥ 10.
  Expert iteration only explores up to the training distance (d ≤ 6), so it does not cover longer proofs.
- **Verified proofs stay near-optimal (H7d).** The shortest-of-4 selection keeps `solve` − `opt` ≤ 4
  points. Unlike C2, there is no shortcut contamination: every intermediate state is checked.
- **Side observation (exploratory, not preregistered):** on unseen word lengths, T(1024)+ST beats full
  imitation. W at n16 d4 scores 79.1 against 45.9, and at n20 d4 39.2 against 15.7; P is mixed. A
  plausible cause is that self-generated proofs follow the model's own varied move choices, rather than
  the canonical "leftmost" move, which ties the target to absolute position. This needs a controlled test;
  D2c's set-valued loss addresses the same issue.

### 2. Can structured policies bootstrap from verified outcomes alone?

- **Partially, and only with a structured action space.** The policy (pointer over (position, axiom) +
  HALT) bootstrapped in 1 of 3 seeds. Seed 18 reached 84% at d6, 51% at d10 and 36% at n20 d6, without a
  single demonstration. Seed 17 learned only the shortest proofs (21% at d2) and seed 19 never left the
  floor (3% at d2). The proof rate during training separates them early: 69% vs 14% vs 3% of attempts.
- **The writer never bootstraps.** It found 1 proof in 102,400 attempts in total over 3 seeds. A random
  writer almost never emits a legal rewrite.

Lesson for the prover: **the action space must make legal moves likely under a random policy, so that
outcome-only exploration can start.** Structured actions (tactic + argument pointer), and probably
legal-move masking from the proof assistant, are prerequisites. Bootstrapping is exploration-limited and
seed-dependent. A curriculum over goal difficulty, or a handful of demonstrations (even 16 instances
suffice here), removes the dependence.

## Costs

| arm | train time (GPU, 6 concurrent jobs) |
|---|---|
| T only | 150–200 s |
| +ST | 300–900 s; the 256 × 4 rollouts every 20 steps dominate |

## Consequences

- LVR-Prover v1: start from a handful of demonstrations plus verified expert iteration with structured
  actions. Do not rely on pure outcome bootstrapping without a curriculum.
- Expert iteration alone does not reach long proofs. Combine it with external search during data
  collection and evaluation, and with a curriculum on proof length.
- D2c uses the set-valued loss and tests representations for larger objects (`reports/roadmap_D2c_prover.md`).
