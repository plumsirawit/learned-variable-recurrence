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

## Final result, R = 2 (2026-12-19 23:06 CET; scripts/s3_analysis.py → reports/prover/s3_final.json)
- **S3: 140 and 153 verified** (mean 146.5; pass@2 171) against C 84 / 92 / 87 (mean 87.7; pass@3 125).
  - Primary: sign-flip permutation S3 − C = +58.8 proofs per run, p < 5e-6 (no permutation out of 200,000 reached
    it). **Pre-registered criterion met: re-expansion helps per run.**
  - The two S3 runs overlap more (Jaccard 0.71) than C runs do (0.54–0.60).
  - S3 ∪ solves 63 theorems that no C run solves; the C runs solve 17 that neither S3 run solves.
- **Cost (unchanged from run 1):** 25.6–25.8 expansions, 185–186 Lean calls, 71–72 s per theorem; 134 / 137
  theorems (19%) hit max_s. C uses 22.4–24.6 Lean calls and 4.2–5.1 s. Ratio of Lean calls r = 7.9.
- **Budget-matched secondary (r ≈ 8):**
  - Against the pre-registered char-family curve (C, CP, mix): expected union 164 at 7 runs (≥ 164 at 8) vs S3 146.5.
    **Independent runs with a policy mix beat re-expansion at matched Lean calls**, at about half the wall time
    (8 × ~4.5 s ≈ 36 s vs 72 s per theorem).
  - Against restarts of the single C policy (not pre-registered, extrapolated): the observed C-only union is
    87.7 → 111.3 → 125 for 1–3 runs. A geometric extrapolation of the increments (23.6, 13.7; ratio ≈ 0.58) gives
    ≈ 143 at 8 runs. That is **about equal to S3** (146.5), within the ±5 run noise. This number is an extrapolation
    from three points, not a measurement.
- **Pre-registered reading:** S3 is below the budget-matched char-family union, so "diversity wins". Against pure
  same-policy restarts it is roughly a tie, so search structure adds about nothing beyond resampling at this
  budget. Practical recommendation: when the frontier empties, restart with fresh samples or a different policy
  rather than re-expanding the best-scoring states; evaluate search changes against budget-matched repeated runs.
- Scope: one policy (5M-class char model), dev split, one rho (2.0, not tuned), clock-truncated on 19% of theorems.
  A rho sweep or a restart arm measured directly (not extrapolated) would settle the single-policy comparison; it is
  not queued (it falls under Science v2 B1 budget curves).
