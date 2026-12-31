# D1-E0 · lexicalized implication chains

One seven-vertex directed path with shuffled propositions and edge order. Prompt encodes six adjacent pairs followed by source and destination. Targets are reversed edge indices plus EOS, rendered into a nested Lean application. Distractor edges are deliberately unused. All 96 development strings are distinct from training. Variable renaming can yield equivalent tasks. No topology transfer claim.

| Seed | Verified /96 | Depth 1 /32 | Depth 2 /32 | Depth 3 /32 | Last minibatch NLL |
|---|---:|---:|---:|---:|---:|
| 17 | 3 | 3 | 0 | 0 | 1.472 |
| 29 | 5 | 5 | 0 | 0 | 1.492 |
| 43 | 7 | 7 | 0 | 0 | 1.458 |
| Reverse graph traversal | 96 | 32 | 32 | 32 | — |

Mean 5/96, sample SD two problems across seeds. A fixed one-edge guess has expectation 32/6 = 5.33 by edge permutation symmetry. No evidence of composition. Exact paths are unique and were batch-compiled in Lean with no axioms. Nonmatches are charged as failures. No search or external teacher. No justification for RLVR on this representation.

2,263,680 parameters including 49,728 tied embedding parameters. Five pre-RMSNorm blocks, width 192, six MHA heads, causal SDPA, RoPE and SwiGLU width 512. FP32 AdamW. 1,200 updates of 32, 38,400 draws with replacement over 12,288 examples. 18 positions per example including padding gives 691,200 processed positions per run, roughly 9.39 TFLOPs using 6ND, excluding attention score work. About 42 s of measured loop time, including periodic replay and excluding checkpoint serialization and setup. See process costs in the ledger.

Seed 17 resumed from a forced stop at 300. At 600 the strict output checker rejected unused-binder linter messages alongside axiom checks. We disabled that specific linter in generated fixtures and replayed from 500. The uninterrupted repeat and recovered run have exactly equal model, optimizer, sampler and torch RNG tensors. Checkpoint file hashes differ due to recorded timings and history. Keep seed 17 in the analysis.
