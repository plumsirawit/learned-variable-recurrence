# Search budget use (FINAL, 2026-12-19 23:06 CET; science → engineering)
Setting: harness v2, +auto, best-first search with k 8, max_exp 32, max_s 120, char TacGen 10.8M, 710 dev theorems.
Details: reports/prover/s3_reexpand_protocol.md, scripts/union_growth.py.

1. **Our best-first search wastes most of its budget.** On unsolved theorems it stops after ~3 of 32 expansions,
   because all candidates fail in Lean and the frontier empties.
2. **Solves are stochastic.** Same-policy runs overlap 54–60% (Jaccard). The union grows 88 → 109 → 125 over 3 runs.
3. **Using the budget helps a lot per run.** Re-expandable nodes (cost + 2 nats per re-expansion) give 140 / 153 (mean 146.5) vs 87.7
   (R = 2 vs 3, p < 5e-6), at ~8× Lean calls and ~16× wall time.
4. **At matched Lean calls, independent runs with a policy mix win:** ≥ 164 for the union of 7–8 char-family runs
   vs 146.5, at about half the wall time. Pure restarts of one policy roughly tie with re-expansion (≈ 143
   extrapolated from 3 runs vs 146.5).
   - Recommendation: give a prover's search loop a restart or diversity mechanism. Restart from the root with fresh
     samples when the frontier empties, or mix policies. Compare any search change against budget-matched repeated
     runs.
   - Final (R = 2): reports/prover/s3_reexpand_protocol.md, reports/prover/s3_final.json.
