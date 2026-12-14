# v2-D2a conclusions: equational rewriting in B⁺₄ (policy vs writer, loop vs stack)

Completed 2026-12-14 17:35 CET: 24/24 runs on GPU, about 5–12 min each. Tables:
`reports/v2D/results_d2a.md`. Preregistration: `reports/preregistration_v2D2.md`.

## Verdicts (seed means of `opt`; "deep" = n = 12, d ∈ {12, 16})

| | criterion | result | verdict |
|---|---|---|---|
| H6a | W-S4 ≥ P-S4 − 5 (n12, d 10/12/16) | W 78.0 vs P 81.0 | **PASS** |
| H6b | L6 − S4 ≥ 5 on deep, both heads | P +3.7, W +7.2 | **FAIL** (passes for W only) |
| H6c | L6 ≥ S14 − 3 on deep, both heads | P 78.2 vs 77.3; W 78.0 vs 75.1 | **PASS** |
| H6d | W − P ≥ 5 at n20 d6, S4 and L6 | S4: 9.7 vs 38.6; L6: 15.6 vs 22.9 | **FAIL** (the writer is worse) |
| H6e | 2T within 2 points at n12 d16 | −4 to −9 points in all 4 | **FAIL** |

## What the data say

1. **Within the trained word lengths, the task is learnable and every arm extrapolates to longer proofs
   to a similar degree.** All arms score ≥ 99.9% for d ≤ 6 and 59–67% at d = 16. Per-decision accuracy at
   d = 16 is 86–94% (`act`), but errors compound over 16 decisions. Failures are mostly fatal (illegal
   step, wrong halt, wandering): `solve` is only a few points above `opt`. This is exactly where
   step-verified search or expert iteration should help. It is the D2b question.
2. **Executing the rewrite costs little (H6a).** Writing the next word token by token, with nothing
   hand-coded but tokenisation, is within 3 points of a pointer policy whose action the environment
   applies, on unseen proof lengths.
3. **Looping gives a small depth benefit at equal parameters, and matches a 3.5× larger stack at equal
   compute.** L6 beats S4 by 3.7 (P) and 7.2 (W) points on deep proofs, short of the preregistered 5 for
   P. L6 (1.95M) equals or beats S14 (6.8M) at the same 14 block applications per decision. More passes at
   test time hurt (H6e), as in the D1 pilot: the loop is a fixed-depth network with shared weights, not an
   anytime computation.
4. **Unseen word lengths are the failure axis, and it is seed-dominated.** At n = 20 (trained on
   n ≤ 12), `opt` ranges from 0% to 80% across seeds of the same arm. The writer generalises worse than the
   policy (H6d fails in the opposite direction), and the deeper or larger bodies generalise worse than S4.
   With global attention over [u; t] and positions never seen, this is the length failure seen in v2-A/v2-C
   global arms. In v2-C the local band plus compaction fixed it. Here the decision is goal-conditioned and
   may need global context, so a local step is not obviously sufficient. That is an open design question,
   not a result.

## Costs (mean over seeds)

| arm | params | block apps per decision | train time (GPU) |
|---|---|---|---|
| S4 | 1.95M | 4 | about 300 s |
| L3 | 1.95M | 8 | about 470 s |
| L6 | 1.95M | 14 | about 710 s |
| S14 | 6.83M | 14 | about 690 s |

Inference is 2–4 ms per item per decision step in batched rollouts. The BFS reference is exact and takes
milliseconds at n = 12.

## Consequences for the plan

- D2b (supervision ladder) goes ahead on the S4 body with both heads. S4 is the cheapest, and its depth
  behaviour is close to the others.
- The loop's benefit on these decision tasks so far is parameter efficiency at fixed compute (H6c), not
  extrapolation from extra iterations (H6e). Input-dependent iteration needs a training signal for "think
  longer". That signal could be halting with a discrete state, as in v2-B, or verifier-driven search. It
  does not come from a fixed T.
- Length generalisation of goal-conditioned decisions needs its own design: a local-band step with
  aligned u/t, or relative-position-only attention, compared against the same global arms. This is a
  candidate for D2c.
