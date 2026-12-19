# S3: re-expandable best-first search (pre-registered 2026-12-19 17:30 CET, before any S3 GPU run)

## Motivation (CPU analysis, scripts/union_growth.py)
- In the R-tok dev searches, an unsolved theorem uses only **~3 of its 32 expansions**. The search stops because the
  frontier empties: all k = 8 candidates of each expanded node fail in Lean. A C run uses 22–25 Lean calls and 3.2–3.6
  expansions per theorem, about 4–5 s.
- Solves are highly stochastic. Three runs of the same C policy overlap with Jaccard 0.54–0.60. Expected union of the
  char-family runs (C×3, CP×3, mix): 85.8 → 113.7 → 129.9 → 141.3 → 150.0 → 157.5 → 164.0 after 1–7 runs.
  Of 164 theorems solved by some char run, only 29 are solved by all 7. Over all 13 harness-v2 +auto dev runs
  (C, CP, mix, S16P, v1, P2C, EI2) the union is 182 of 710 and still growing by ~3 per run.
- Hence the search budget is mostly unused, and fresh samples at the same nodes often succeed.

## Intervention
`m4_search` spec `"reexpand": rho`. When a node is expanded it is pushed back onto the queue with its cost increased
by rho nats, so it can be expanded again with fresh samples. Children are still deduplicated by goal. Search ends only
at max_exp = 32 or max_s = 120. **rho = 2.0**, fixed a priori (a re-expansion ranks like a child with probability
e^-2 ≈ 0.14) and not tuned. Everything else is identical to the C searches: policy rtok_C_lr0.001, k 8, temp 1.0,
harness v2, +auto, 710 dev theorems, GPU alone under the lock.

## Evaluation
- **R = 2 S3 runs.**
- **Primary:** S3 vs C (R = 3: 84 / 92 / 87), sign-flip permutation on per-theorem solve rates, two-sided.
  "Re-expansion helps" requires S3 > C with p < 0.05.
- **Budget-matched secondary.** This is the question that matters: does spending the extra budget inside one search
  beat spending it on independent restarts?
  - Measure Lean calls per theorem for S3.
  - Compare S3 verified against the expected union of r independent C-family runs, where r = S3 calls / C calls
    (about 23.4 per run), interpolated on the curve above.
  - If r > 7, compare against 164 (the union of 7 runs) and label it as a lower-budget comparison.
  - Expected wall time is up to ~10× a C run. Wall time is reported but is not the budget, because max_s can bind.
    Report the fraction of theorems that hit max_s.
- **Interpretation:**
  - If S3 ≈ the budget-matched union: search structure adds nothing beyond resampling.
  - If S3 is clearly above it: depth or focus matters.
  - If S3 is below it: diversity wins, and the practical prover should restart rather than re-expand.

## Compute
2 tickets of ~0.5–1 h each (isolated). They are queued only when my 24 h GPU share is back near target (≤ ~45%) or the
GPU would otherwise idle.

## Interim result, run 1 of 2 (2026-12-19 19:10 CET)
- **S3 run 1: 140 verified** (141 solved) of 710, against C 84 / 92 / 87 (mean 87.7).
  - Sign-flip permutation S3 − C: +52.3 proofs, p < 1e-5 (R 1/3).
  - S3 solves 37 theorems that no C run solved; the C runs solve 22 that S3 does not.
  - 13 theorems are new compared with all 13 earlier harness-v2 dev runs (union 182 → 195).
- **Budget.** 25.8 expansions, 186 Lean calls and 71 s per theorem, against C at 3.3, 23.4 and 4.5 s. That is about
  8.0× the Lean calls and about 16× the wall time. 134 theorems (19%) hit max_s = 120 s, so the clock truncated S3 on
  those.
- **Budget-matched secondary (provisional, R = 1).** S3's 8× calls correspond to r ≈ 8 independent runs. The expected
  union of char-family runs is 164 at r = 7, so ≥ 164 at r = 8, against S3's 140. **Independent restarts beat
  re-expansion at matched Lean calls**, and they also use less wall time (8 × 4.5 s ≈ 36 s per theorem vs 71 s).
  - Caveat 1: the char-family union mixes 3 policies (C, CP, mix), which is more diverse than restarts of one policy.
    The C-only curve is 87.7 → 108.7 → 125 over 3 runs.
  - Caveat 2: S3 was clock-truncated on 19% of theorems.
- Reading so far: the early-exhaustion problem is real and costly. Using the budget gives +60% proofs per run. But
  diversity (fresh roots, different policies) buys more per Lean call than focusing on the best-scoring states.
