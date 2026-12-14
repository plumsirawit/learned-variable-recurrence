# v2-D2a preregistration: equational rewriting in the positive braid monoid, policy vs writer, loop vs stack

Frozen 2026-12-14 16:27 CET, before any core run. Exploratory runs and changes after this time are marked
as amendments. Plan: `reports/plan_v2D2.md`. Environment: `lvr/bench_v2d2.py`. Runner:
`scripts/train_v2d2.py`. Grid: `configs/v2D/d2a.jsonl`. GPU queue with courtesy watchdog:
`scripts/run_queue_gpu.py` (runs stop if another user's GPU process appears; an interrupted run restarts
from scratch with the same seed).

## Task

Given words u and t over σ₁..σ₃ (B⁺₄) with u = t in the monoid, rewrite u into t with these axioms:
- far commutation;
- the braid relation.

At each step the model makes one goal-conditioned decision, and must HALT exactly when u = t. Distances
come from exact BFS. Training uses words of length n ∈ U{8..12} and states at distance d ∈ U{0..6} from a
uniform random goal. The target is the canonical optimal move: the lowest action index among the moves that
reduce the distance, or HALT at d = 0.

## Arms (about 1.95M params except S14, 6.8M; d = 192, 6 heads, FFN 880; RoPE)

| arm | head | body | block applications per decision |
|---|---|---|---|
| P-S4 | policy: pointer over (position, axiom) + HALT; the environment applies the action | 4-block stack | 4 |
| W-S4 | writer (LVR proper): writes the whole next word itself + HALT bit; the step must be one legal rewrite | 4-block stack | 4 |
| P-L3, W-L3 | as above | encoder + 2-block core × 3 + decoder (shared core) | 8 |
| P-L6, W-L6 | as above | core × 6 | 14 |
| P-S14, W-S14 | as above | 14-block stack (matched compute to L6) | 14 |

Seeds 17, 18, 19. Each run trains for 8000 steps at batch 256, with AdamW 1e-3, a cosine schedule to 0.1
and clip 1.0. All runs use the same budget. Loops are also evaluated at 2T. The model never sees an illegal
action masked out: an illegal step, or a written word that is not a single legal rewrite, counts as failure.

## Test (opened once, after all 24 runs; 500 pairs per cell; seed 20261216)

- Proof length at n = 12: d ∈ {2, 4, 6} (in distribution) and {8, 10, 12, 16} (extrapolation).
- Word length at d ∈ {4, 6}: n ∈ {16, 20} (unseen lengths).

Metrics:
- `opt`: halts at t in exactly d steps.
- `solve`: halts at t within 2d + 4 steps.
- `act`: the first decision is optimal.

Costs: params, block applications, train seconds and ms per item.

The reference is BFS. It is exact, and costs milliseconds at n = 12 and about 1 s at n = 20, d = 10. As in
v2-C/D1, the question is learnability and extrapolation, not speed.

## Hypotheses (seed means of `opt`)

- **H6a (execution is free).** W-S4 ≥ P-S4 − 5 points on the mean over n = 12, d ∈ {10, 12, 16}: writing the
  rewritten word itself costs no accuracy against a policy whose actions the environment executes.
- **H6b (looping helps).** L6 − S4 ≥ 5 points on the mean over n = 12, d ∈ {12, 16}, for both heads.
- **H6c (matched compute).** L6 ≥ S14 − 3 points on the same mean, for both heads.
- **H6d (length).** W − P ≥ 5 points at (n, d) = (20, 6), for both S4 and L6 bodies (the writer's
  position-wise output might transfer to longer words better than a pointer over 2n actions).
- **H6e (test-time iteration).** L3 and L6 at 2T stay within 2 points of trained T on n = 12, d = 16, for
  both heads.

None is assumed to hold. D1 (running on CPU in parallel) tests the loop question on pancake sorting. D2a is
frozen before D1's verdicts, so neither informs the other's design.

## Pilot log (4000 steps, seed 1, 200 test items; not evidence)

`opt` (%):

| arm | n12 d8 | d10 | d12 | d16 | n16 d6 | n20 d6 |
|---|---|---|---|---|---|---|
| P-S4 | 98 | 88 | 82 | 56 | 62 | 23 |
| W-S4 | 96 | 90 | 83 | 52 | 33 | 4 |
| P-L3 | 95 | 88 | 78 | 42 | 47 | 9 |
| W-L3 | 98 | 92 | 91 | 62 | 74 | 27 |

d ≤ 6 is 100% for every arm. Length extrapolation is the weak axis. Single-seed differences are large and
inconsistent across bodies, which is why there are 3 seeds.

## Next (not frozen): D2b, supervision ladder

D2b uses k traced goals plus expert iteration on outcome-only goals. A rollout that HALTs at t through legal
steps is a checked proof, so its steps become targets. Unlike C2, the intermediate steps are verified, so
"right answer, wrong path" cannot be reinforced.

## Amendments

- 16:30 (disclosure, no design change). The pilot evaluated on the test generator: its 200 pairs per cell are
  the first 200 of the 500 test pairs. No design choice was tuned on them: the arms, steps and evaluation
  grid were fixed before the pilot finished, except that the number of steps was doubled to 8000. The D1
  pilot did the same. Future pilots use the dev generator only.
- 17:05 (disclosure, no design change). Each run writes its test numbers when it finishes, and the
  analysis script reads them as they arrive (10/24 at 17:00), as in C2 and D1. The grid, arms and
  hypotheses are frozen, so this cannot change the design. "Opened once" means no run is re-trained or
  re-selected after its test numbers are seen.
