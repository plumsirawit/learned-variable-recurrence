# D1-E14 · Capacity, training compute and verified progress

Owner-prioritized exploration, frozen 19 December before the large fits. A win over a symbolic heuristic is **not** an entry criterion. This experiment compares two sizes. It cannot fit a scaling law. The 100–150M gate stays closed.

## Coupled comparison

Uniform framework, from-scratch weights, 543 symbols including UTF-8 fallback, 384 goal characters and 127 action tokens, tied embeddings, RMSNorm, RoPE, SwiGLU, causal multi-head attention. BF16 action-only imitation of the v2 human pool, no teacher examples. Batch 32, fused AdamW (0.9, 0.95), weight decay 0.1, clip 1, 5% warmup, cosine to 10%. Use identical row-index stream by seed. Report padded 6ND (ignoring attention score cost), actual positions, output targets, repeated examples, elapsed time and memory separately.

| Arm | Trainable | Embeddings | Width × layers, heads, hidden | Updates | Examples |
|---|---:|---:|---|---:|---:|
| reference | 11,331,200 | 173,760 | 320 × 9, 8, 864 | 12,000 | 384,000 |
| large | 38,236,160 | 278,016 | 512 × 12, 8, 1376 | 12,000 | 384,000 |
| compute | 38,236,160 | 278,016 | 512 × 12, 8, 1376 | 3,556 | 113,792 |

Compare large vs reference at matched data. Compare compute vs reference at approximately matched padded 6ND. Compute uses its own shorter cosine schedule. These are different comparisons. Rates 0.0003 and 0.001 for **every** arm at seed 17. Select by mean action NLL over tokens on the frozen E7 calibration subset of 362 short development actions, lower rate wins ties. Reuse E9 wide-T for reference and charge its whole exclusive turn against this allowance. Confirm the selected configurations at seed 29 with a new coupled example stream, no retuning. Report tuning failures. Throughput is measured, not matched by update count.

If the larger arm is still learning (last 1,000 updates' mean train NLL at least 2% below the preceding 1,000, or better calibration than compute), extend the study with a 24,000-update fresh fit at the selected rate. Prefer running both sizes at this budget, seed 17. This doubles draws on the same pool, with diminishing new examples. Compare genuine pool expansion separately via E7 T versus E9 wide-T. Track effective vocabulary, data diversity and repetition rather than treating an extra pass as new data. Never substitute a partial checkpoint for a completed treatment.

## Evaluation

* Fresh-by-site panel of the next 512 direct Mathlib development roots, excluding all sites of E1 through E13. Same order, no original proof as input. Require the source split and hashes at evaluation. Multiple roots can share a file. No new test or reserve access.
* Measure held-out first-action loss on every aligned reference that fits 127 action tokens and report the count, exact matches, tactic-head matches and argument-identifier precision and recall. Record unseen and visible identifier subsets separately. The human solution is one valid route, so exact matching does not establish utility.
* On **all** sites, decode one greedy action on CPU. Separate safe grammar coverage, syntax acceptance, applicable tactics, changed Lean goals, immediate verified proofs and bounded follow-up proofs. Record unchanged states and failures. Preserve standalone wins even if a later automation tactic is unavailable. Only credit complete proofs rechecked twice at the original prefix and named axioms. Never use admitted goals as proof evidence.
* Compare fixed aesop and grind, plain simp and four goal-name slots as in E10. Measure gains over the combined controls and beyond the same automation postlude. Include all costs of generation and verification separately. Report paired outcomes and uncertainty clustered by source file. Two paired seeds cannot independently estimate a capacity curve.

The cap is four exclusive GPU hours **including the reused reference ticket**, queue waiting excluded. Check the shared ledger before every new turn and interrupt with a buffer. No concurrent Track D requests, and a new FIFO ticket for each stage. CPU-only development scoring, profiling and verification are additional costs. Prioritize the two full treatment fits, approximate matched compute, paired seeds and training-budget diagnostic. Any failure stays in the accounting.
