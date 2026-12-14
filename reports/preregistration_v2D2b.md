# v2-D2b preregistration: supervision ladder for braid-monoid rewriting (traces → verified expert iteration → outcome only)

Frozen 2026-12-14 18:09 CET, before any core run. Environment and task as in D2a
(`reports/preregistration_v2D2.md`). Runner: `scripts/train_v2d2.py` (spec `trace_k`, `st`). Grid:
`configs/v2D/d2b.jsonl`. GPU queue with courtesy watchdog: `scripts/run_queue_gpu.py`.

## Question

How much step-level supervision does a small goal-conditioned rewriting model need? Can expert iteration
on **step-verified** proofs replace traces? This is the decision-task analogue of v2-C2. Here every
intermediate step is checked (each step must be one legal rewrite, and the proof must HALT at t), so the
C2 failure mode "right answer through wrong intermediate states" is impossible by construction.

## Arms (body S4 for both heads, 1.95M params; 8000 steps; batch 256; otherwise as D2a)

- **T(k):** training pairs come only from k traced instances. Each instance is (u, t), with
  d(u, t) ~ U{1..6} and n ~ U{8..12}, plus its full canonical optimal trace ending in HALT.
  k ∈ {16, 128, 1024}.
- **T(k)+ST:** as T(k). In addition, half of each batch comes from expert iteration (`st` = 0.5). Every 20
  steps, 256 new outcome-only instances are drawn: only (u, t) is given, and the distance is used only for
  logging. Each gets 4 rollouts: 1 greedy, then 3 sampled at temperature 1, each up to 24 steps. The
  shortest rollout that HALTs at t through legal steps adds its (state, decision) pairs to a FIFO buffer
  of 20k pairs. Mixing starts once the buffer has ≥ 51 pairs per word length (`st_min` 256).
- **ST only (k = 0):** no traces. Every batch comes from verified proofs the model found itself, starting
  from random initialisation. Steps are skipped while the buffer is below `st_min` 32 (6 per length);
  that threshold was lowered so bootstrapping can start.

Heads P (policy) and W (writer), seeds 17, 18, 19. That makes 2 × (3 × 2 + 1) × 3 = **42 runs**.

The full-imitation reference is D2a P-S4 and W-S4 (fresh instances every batch, about 2M traced pairs).
The traced pairs in T(k) are about 4.5 × k.

## Test

Same 11 cells and the same test generator as D2a, 500 pairs per cell: n = 12 with d ∈ {2, 4, 6, 8, 10,
12, 16}, plus n ∈ {16, 20} with d ∈ {4, 6}. Metrics `opt`, `solve` and `act`. Supervision counts are
logged: traced pairs, verified-proof pairs added, and proof rate.

## Hypotheses (seed means of `opt` unless stated)

- **H7a (expert iteration helps when traces are scarce).** T(128)+ST − T(128) ≥ 10 points at n12 d6, for
  both heads.
- **H7b (near full imitation with 1024 traced instances).** T(1024)+ST is within 5 points of D2a full
  imitation (same head, S4), averaged over n12 d ∈ {10, 12, 16}.
- **H7c (bootstrapping from outcomes alone).** The k = 0 policy (P) reaches ≥ 50% at n12 d6. Pilot-based
  prediction: the writer (W) fails to bootstrap (< 5%), because a random writer almost never produces a
  legal rewrite.
- **H7d (verified proofs stay near-optimal).** In the +ST arms, `solve` − `opt` at n12 d10 is ≤ 5 points:
  the shortest-of-4 selection does not drift towards long proofs.
- **H7e (expert iteration helps beyond the training distance).** T(1024)+ST − T(1024) ≥ 5 points at
  n12 d16, for both heads.

None is assumed to hold.

## Pilot log (seed 1, dev-only pilot generator, 200 pairs per cell; not evidence)

Pilot runs: 6000 steps for k > 0 and 8000 steps for k = 0. `opt` (%):

| run | n12 d4 | d6 | d10 | d16 | n16 d6 |
|---|---|---|---|---|---|
| P T(64) | 52 | 25 | 8 | 2 | 22 |
| P T(64)+ST | 99 | 94 | 71 | 29 | 62 |
| P T(512) | 99 | 92 | 56 | 22 | 45 |
| P T(512)+ST | 100 | 99 | 81 | 39 | 73 |
| W T(64) | 32 | 17 | 2 | 0 | 5 |
| W T(64)+ST | 96 | 83 | 51 | 19 | 25 |
| W T(512) | 99 | 93 | 64 | 26 | 18 |
| W T(512)+ST | 100 | 99 | 89 | 46 | 8 |
| P k = 0 (ST only) | 60 | 37 | 16 | 5 | 19 |
| W k = 0 (ST only) | 0 | 0 | 0 | 0 | 0 |

The k = 0 writer found 3 proofs in 102,400 attempts and never trained. The k = 0 policy started training
after 280 steps and proved 51% of its attempts overall. H7c's 50% threshold was set above the pilot's 37%
on purpose: the pilot's 37% would not satisfy it.

## Amendments

- 18:25 (correction to the pilot log; no design change). The k > 0 rows of the pilot table are the final
  **dev** evaluation (256 pairs per cell, dev generator), not the 200-pair pilot generator. The k = 0 rows
  are the pilot generator. Neither touches the test generator. On the pilot generator, the k = 64 rows
  read P T 41.5 / T+ST 97.0 and W T 21.0 / T+ST 88.5 at n12 d6. These are higher than the dev numbers but
  in the same direction.
