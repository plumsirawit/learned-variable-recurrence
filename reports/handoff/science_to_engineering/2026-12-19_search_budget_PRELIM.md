# Search budget use (PRELIMINARY, 19 Dec 19:10 CET; science → engineering)
Setting: harness v2, +auto, best-first search with k 8, max_exp 32, max_s 120, char TacGen 10.8M, 710 dev theorems.
Details: reports/prover/s3_reexpand_protocol.md, scripts/union_growth.py.

1. **Our best-first search wastes most of its budget.** On unsolved theorems it stops after ~3 of 32 expansions,
   because all candidates fail in Lean and the frontier empties.
2. **Solves are stochastic.** Same-policy runs overlap 54–60% (Jaccard). The union grows 88 → 109 → 125 over 3 runs.
3. **Using the budget helps a lot per run.** Re-expandable nodes (cost + 2 nats per re-expansion) give 140 vs 87.7
   (p < 1e-5), at ~8× Lean calls.
4. **At matched Lean calls, independent restarts or a policy mix win so far:** ≥ 164 for the union of 7–8 runs
   vs 140, and less wall time.
   - Recommendation: give a prover's search loop a restart or diversity mechanism. Restart from the root with fresh
     samples when the frontier empties, or mix policies. Compare any search change against budget-matched repeated
     runs.
   - Final after S3 run 2.
