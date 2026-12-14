# Preregistration v2-D1: does shared-weight recurrence help a small policy choose primitives? (FROZEN 2026-12-14 13:37 CET)

First block of v2-D (`reports/v2D_proposal.md`). The direction was requested by the owner through the
forwarded review. Environment: `lvr/bench_v2d.py`. Runner: `scripts/train_v2d.py`.

## Task D1: pancake sorting as goal-conditioned primitive selection

- **State:** a permutation of 9 pancakes.
- **Primitives:** 8 prefix reversals (flip k = 2..9).
- **Goal:** the sorted stack.
- **Labels:** exact BFS over all 9! states gives the optimal distance d(p) (maximum 10) and the set of
  optimal actions for every state. The operation sequence is never given; the policy chooses one primitive
  per decision.
- **Extrapolation axis: solution depth.** Train on states with d ≤ dmax; test on deeper states. The
  problem size stays fixed so that no unseen tokens appear.
- **Variants:**
  - **D1a:** dmax = 6, test d = 7–10.
  - **D1b:** dmax = 4, test d = 5–10. More headroom.

## Arms

All arms are pre-norm Transformer policies with d = 192, 6 heads, FFN 880, RoPE, a pointer head and
bidirectional attention.

| arm | structure | parameters | block applications per decision |
|---|---|---|---|
| S4 | untied stack of 4 blocks | 1.95M | 4 |
| L3 | encoder, shared 2-block core × 3, decoder | 1.95M | 8 |
| L6 | encoder, shared 2-block core × 6, decoder | 1.95M | 14 |
| S14 | untied stack of 14 blocks | 6.83M | 14 (compute-matched to L6) |

- **Training:** imitation of optimal actions, with loss −log Σ_{k ∈ opt(p)} π(k). Training states are
  sampled uniformly by distance 1..dmax, then uniformly within each distance. 6000 steps, batch 256,
  AdamW 1e-3 with cosine schedule, 3 seeds (17–19). That makes 2 variants × 4 arms × 3 seeds = **24 runs**.
- **Test:** 1000 states per distance (D1a d = 4, 7, 8, 9, 10; D1b d = 3, 5–10), from Random(20261215·100 + d), evaluated once at the end. Loop arms
  are also evaluated at T_test = 2T, with no retraining.

## Metrics (per distance d)

- `act`: the argmax action is optimal.
- `opt`: the greedy rollout reaches the goal in exactly d flips.
- `solve`: the greedy rollout reaches the goal within 2d flips.
- `beam4_opt`: beam search of width 4 on summed log-probabilities finds a d-flip solution.
- Costs: parameters, block applications per decision, training wall-clock, measured ms per item.

The reference solver (BFS table lookup, or the greedy 2n − 3 algorithm) is exact and far cheaper; as in
v2-C, the question is learnability and extrapolation, not efficiency.

## Hypotheses (seed means; "deep" = d = 9)

- **H5a (recurrence helps decisions).** L6 − S4 ≥ 5 points of greedy `opt` at d = 9, in each variant.
- **H5b (parameter efficiency at matched compute).** L6 ≥ S14 − 3 points of greedy `opt` at d = 9, in
  each variant.
- **H5c (test-time iteration).** Loops evaluated at 2T keep `opt` at d = 9 within 2 points of their trained
  T, in each variant and for each of L3 and L6.
- **H5d (exploratory; search vs internal iteration).** S4 + beam 4 (16 block applications per depth step)
  against L6 greedy (14), on `beam4_opt` and `opt`, at d = 7–10.

None is assumed to hold. The 2000-step pilot (seed 1, D1a, 200 test items) showed **no advantage of
looping**: d = 9 `opt` S4 81, L3 78, L6 78, S14 77. It also showed degradation at 2T: L3 69, L6 70. H5a and
H5c may well fail; they are preregistered as stated so that a null result counts as one.

## Scope and framing

This tests one cheap form of LVR on a decision task: extra shared-weight iterations per decision, at fixed
T. It does not use discrete per-iteration state, learned halting, outcome-only training or search
training. Those follow in later D blocks (expert iteration with an exact step verifier, D2 equational
rewriting) and depend on this result.

## Pilot log (2000 steps, seed 1, D1a; not evidence)

Each cell is `act` / `opt` / `beam4_opt` at the given distance. Pilot test sets had 200 items.

| arm | d = 7 | d = 8 | d = 9 | d = 10 |
|---|---|---|---|---|
| S4 | 92 / 87 / 100 | 90 / 81 / 95 | 94 / 81 / 97 | 99 / 90 / 99 |
| L3 | 90 / 86 / 95 | 92 / 85 / 95 | 94 / 78 / 94 | 100 / 89 / 99 |
| L3 at T = 6 | 87 / 78 / 91 | 90 / 79 / 93 | 91 / 69 / 87 | 99 / 79 / 97 |
| L6 | 92 / 89 / 98 | 92 / 82 / 95 | 93 / 78 / 94 | 99 / 89 / 100 |
| L6 at T = 12 | 86 / 81 / 94 | 92 / 81 / 94 | 90 / 70 / 92 | 99 / 83 / 98 |
| S14 | 92 / 90 / 97 | 93 / 85 / 95 | 94 / 77 / 95 | 99 / 88 / 100 |

Training wall-clock for the pilot: S4 346 s, L3 1025 s, L6 1760 s, S14 1126 s.

## Amendments

- 2026-12-14 13:45: header time corrected to the commit time of the freeze (e346d36); no content change.
