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

### Operational measurements

At seed 17 the training schedule preflight counted 183,432 distinct v2 examples for the reference and large arms, 89,027 for compute and 216,133 for the optional longer run. Computation per 6ND in the short large run is 99.85% of reference. Padded attention work and execution rates are measured separately. A held-out first action longer than the training cap is excluded only from loss. Exact action and head matches and the multiset of identifiers after the first identifier use all 512 targets. Visible means present in the model's visible goal suffix. Report training-unseen identifiers separately.

Every raw proposal is sent as an escaped string to a Lean tactic parser. Only the E8 safety grammar permits execution. Unsupported actions that parse remain unexecuted. A diagnostic module inspects the pretty-printed pending goals from the identical root, restoring state after each attempt. A changed state is an applicable tactic leaving a different nonempty goal list. It can represent more work. A tactic closing the root in the instrumented module is only a diagnostic. Direct verification uses uninstrumented prefixes and independently checks all permitted proposals. For a changed state that did not close directly, try exactly the E8 all-goals postlude. Verify each success again from scratch. Any missing tactic remains a failure. Compare against the same rule for aesop, grind, plain simp and the first four name slots, reporting the union. The postlude is never appended to an already verified proof.

### Header audit before model evaluation

The three-site smoke encountered an incomplete header at local index 1. The historical extractor takes the first assignment followed by a tactic proof and can stop at an optional argument's default value. Seven of these 512 prefixes have mismatched delimiter counts. Keep all 512 in the denominator and label these seven invalid_header for all Lean actions. Never run an action on these partial headers. Their original trace goals remain available to prediction metrics. The three-site smoke used fixed tactics only. No new sample selection.

Historical audit through d5c1d4e. No known verified positive had an unbalanced extracted header. Unbalanced counts were 1/96 initial, 5/192 incremental, 5/512 calibration, 2/512 scale, 1/512 replication and 7/768 direct. The two train panels had 9/1,024 and 144/16,384 respectively. The sample populations and earlier scores remain unchanged. Calibration loss uses aligned goal strings, without compiling headers.

Identifier scoring uses a multiset intersection after dropping the first identifier and a fixed list of common Lean keywords and placeholders, with exact spelling and qualification. Unseen means absent from all target identifier multisets actually sampled in this run. Visibility refers to the truncated goal input. Neither is a proof that an identifier resolved to the intended declaration.

### Reference and controls

The 11.33M T reference selected 0.001 with 0.64925 nats/action token versus 0.65851 at 0.0003. The v1 reference with the same example count and learning-rate sweep selected 0.001 at 0.75192. More data diversity reduced calibration NLL by 13.7%, despite v2 seeing slightly fewer action tokens. No causal claim about reasoning. Reference ticket 0.1904 exclusive hours, accounted once in the E9-wide-T ledger row.

On 512 new sites from 178 development files, 56 close with aesop or grind. Including direct plain simp and four name slots raises this to 69. The same controls with the fixed finisher reach 74. In isolation, the first name slot changes 229 open states, directly closes 15 and adds 20 through the finisher. All instrumented closure counts agree with independent double checks. The oracle-free controls took 8,808 CPU seconds including instrumentation.

### Seed 17 calibration and extension decision

| Arm | NLL at 0.0003 | NLL at 0.001 | Effective positions | Target tokens | Approximate padded PFLOP |
|---|---:|---:|---:|---:|---:|
| 11.33M reference | 0.65851 | **0.64925** | 110,096,276 | 14,383,718 | 12.43 |
| 38.24M matched data | 0.64387 | **0.64316** | 110,096,276 | 14,383,718 | 41.95 |
| 38.24M matched compute | **0.74757** | 0.79133 | 32,585,682 | 4,258,528 | 12.41 |

At matched data the selected large fit improved calibration NLL by 0.94%. At 99.85% of the reference's padded 6ND the selected large fit was worse by 15.1%. Its shorter run saw 89,027 distinct examples, compared with 183,432. The longer large fit's mean train NLL declined from 0.62393 to 0.60540 in successive final 1,000-step windows, a 2.97% drop. Both extension triggers passed. Proceed to paired seed 29 and 24,000-step fits from fresh seed 17 initializations. Use 0.001 for both extended arms.

Reference training took 326 seconds per fit in loop versus 744–747 seconds for 38.24M at matched data and 220–221 seconds at approximate matched compute. Equalizing the compute estimate did not equalize time on this hardware. Peak allocations were 3.04 and 6.00 GB. All completed jobs reported no competing CUDA PID. The three training tickets including both rates took 0.7491 h. Additional E14b reference charges are tracked separately.

### Additional checks after the first seed

The seed 17 probe marked 18/13/11 proposals as closing the goal for reference/large/compute. Only 12/9/8 passed clean compilation and replay. Failures include bracketed references to the theorem under construction that lead to a recursive definition error. No rejected closure received proof credit.

Preserve the original diagnostics. Separately recompile every changed and unchanged open state in the clean prefix. Require exactly the unsolved-goals error class at the proof header, ordinary displayed goals, no admission warning and no other error. Conservatively exclude tactics mentioning the current declaration's final identifier, including qualified or bracketed occurrences. This may discard legitimate namesakes. Report audited applicability as these open results plus independently verified direct closures. A changed open state remains a diagnostic. Only complete rechecked proofs establish that an action can lead to success.

Also run the same follow-up after skip on all supported headers as a sensitivity control, before attributing a gain to the opener. This adds a standalone simp_all opportunity. Keep the original control union as the primary comparator. The first four E10 slots include a plain simp fallback, so their union with plain simp contains at most three distinct named variants per site.
