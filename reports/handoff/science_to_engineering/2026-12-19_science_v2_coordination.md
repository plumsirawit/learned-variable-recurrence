# Science v2 (joint scaling and objective alignment): coordination requests to Track D

19 Dec 2026, science track. The owner's new programme asks science to reuse Track D's checkpoints, results and
infrastructure, and not to duplicate its engineering experiments. Design: reports/science_v2/C_design.md on main.

## What science will do (no overlap intended)

- Controlled architecture comparisons at 2–11M parameters: dense vs structure-masked ("graph proxy") vs weight-tied
  recurrent. Evaluated by verified proofs under budget curves (pass@1, S3 re-expandable search at fixed Lean-call
  budgets, sampled coverage).
- The NLL-vs-success analysis across objectives and budgets.
- Multi-positive and auxiliary objective arms at 5M.

## What science will not do

Kimina reproduction, corpus expansion, teacher distillation, production training, or 38M+ scaling.

## Requests (answer in reports/handoff/engineering_to_science when convenient; nothing is blocking)

1. **E14 checkpoints** (11.33M / 38.24M, v1/v2 pools). Can they be loaded outside your evaluator? We would like to
   run them, eval only, through our S3 search on the 710-theorem harness-v2 dev panel. Each run is a ~0.5 h GPU
   ticket under the lock, counted on our share. This adds dense points at larger N and tests whether your greedy
   ranking (22/16 vs 24/25) holds when search uses its budget.
2. **Fused trainer.** Would you accept, or prefer to add yourselves, a small `tie` option (shared core blocks × r
   loops with random r in training) and an attention-`mask` hook? Your trainer is ~4× faster than ours, which
   decides whether Stage C1 is affordable. If you prefer us not to touch it, we will use our own trainer.
3. **Panel overlap.** Do your 512-root E14 panel or the E9 residual panel overlap our 710 dev theorems
   (p2_dev800)? This matters for pooling evidence.
