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

## Paired result · 19 December 15:06 UTC

All three selected recipes were retrained from independent random initializations at seed 29. That stream contains 183,342 distinct examples in 384,000 draws for both full recipes and 89,449 in 113,792 draws for compute. None of the nine fits reported a competing CUDA process. Seed 29's reference, large and compute fits took 328, 748 and 221 seconds in loop. Both rates for each seed 17 arm plus the selected seed 29 fits consumed 1.1221 exclusive GPU hours.

| Seed | Arm | Cal NLL | Held NLL | Exact | Head | ID P/R % | Parse | Safe | Direct | Added by follow-up | Total | Beyond 74 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 17 | reference | .64925 | .68752 | 11 | 133 | 10.6/6.1 | 461 | 403 | 12 | 12 | 24 | 4 |
| 17 | large | .64316 | .68160 | 12 | 130 | 9.9/5.4 | 479 | 416 | 9 | 13 | 22 | 3 |
| 17 | compute | .74757 | .79399 | 6 | 102 | 9.3/4.2 | 454 | 420 | 8 | 3 | 11 | 1 |
| 29 | reference | .65872 | .69885 | 8 | 121 | 8.9/4.5 | 472 | 426 | 11 | 14 | 25 | 6 |
| 29 | large | .65645 | .69303 | 7 | 134 | 8.7/4.9 | 483 | 420 | 11 | 5 | 16 | 7 |
| 29 | compute | .75911 | .79886 | 2 | 112 | 6.9/3.7 | 435 | 407 | 4 | 0 | 4 | 1 |

Each row uses the same 512 roots. Held loss covers 484 targets and 20,658 tokens. Identifier recall uses all 2,300 argument occurrences. Among 797 input-visible occurrences the full runs match 120/110 at seed 17 and 83/95 at seed 29. Respectively just 9/11 and 10/9 matches were absent from sampled training actions. Exposure differs by run. Parse acceptance is environment specific and includes unsupported actions. Safe counts are grammar eligibility, irrespective of header usability.

The full 38M run lowers held loss by 0.86% and 0.83% and increases parse counts on both seeds. Its proof counts are lower, with paired changes of −2 and −9. Descriptive 95% file-bootstrap intervals for the success difference in percentage points are [−1.86, +1.01] and [−3.96, +0.19] across 3,000 resamples of 178 files. The two runs add similar numbers over the fixed union. Neither a reliable proof improvement nor equivalence follows. The short large model loses 13 and 21 proofs versus reference, intervals [−4.49, −0.81] and [−6.35, −2.18]. At this compute budget, fewer updates and fewer distinct examples coincide. Larger capacity by itself did not compensate. Both seeds share sites. Intervals do not account for seed or tuning uncertainty.

| Seed | Arm | CPU decode wall s | Cold checks summed s | Seconds per proof beyond 74 |
|---:|---|---:|---:|---:|
| 17 | reference | 65.9 | 1176.8 | 311 |
| 17 | large | 153.1 | 1173.0 | 442 |
| 17 | compute | 145.4 | 1058.4 | 1204 |
| 29 | reference | 66.0 | 1205.1 | 212 |
| 29 | large | 146.6 | 1182.9 | 190 |
| 29 | compute | 156.2 | 989.0 | 1145 |

The unit cost is standalone sequential decode plus summed per-action compiler times, excluding shared diagnostics, fixed controls and training. The measurements include full-panel attempts. A residual-only service would have a different cost. Actual combined CPU evaluation, including shared diagnostics, checking and scoring, used 7,309.79 and 7,359.72 CPU seconds and 1,386.43 and 1,407.06 wall seconds. The common control panel adds 8,808.09 CPU seconds once. The extra transition audit and skip check are separate.

### Audited open states and the standalone finisher

The finisher alone after skip solved 55/512, all within the original 74. It cost 1,417.33 CPU seconds. Across controls and two seeds the additional audit required 2,020.33 CPU seconds, caching identical Lean inputs. Each exclusion below concerns an incomplete script. A completed script is independently compiled and audited from scratch.

| Seed | Arm | Raw applicable | Audited applicable | Changed open | Unchanged | Rejected apparent closures | Changed or verified direct |
|---:|---|---:|---:|---:|---:|---:|---:|
| — | first name | 245 | 223 | 207 | 1 | 0 | 222 |
| 17 | reference | 83 | 69 | 57 | 0 | 6 | 69 |
| 17 | large | 88 | 76 | 62 | 5 | 4 | 71 |
| 17 | compute | 43 | 36 | 23 | 5 | 3 | 31 |
| 29 | reference | 81 | 69 | 53 | 5 | 4 | 64 |
| 29 | large | 66 | 56 | 43 | 2 | 3 | 54 |
| 29 | compute | 20 | 13 | 7 | 2 | 4 | 11 |

Missing open states mainly had a compiler warning about an admission in the incomplete prefix. The diagnostic deliberately excludes those. Lean error recovery can introduce such a warning, including on a prefix whose extension compiles cleanly. Seven neural follow-up successes across arms used open states omitted from this conservative diagnostic. The complete proofs themselves passed twice without such warnings. No partial script was used to claim a proof. The current-name filter also excluded one unique symbolic proposal.

The large-minus-reference changes on changed-or-direct were +2 and −10 with file intervals [−2.24,+3.01] and [−5.62,+1.50] pp. At matched approximate 6ND they were −38 and −53 with intervals [−11.93,−3.57] and [−13.93,−7.14]. The underexposure effect is visible before closure. A capacity benefit at fixed data remains unresolved. The [shared-goal follow-up](second_step.md) conditions on 188 viable changes after the first identifier slot that its own finisher could not close.

### Doubled training budget · seed 17

Fresh initialization and a 24,000-step cosine schedule. Both arms saw 768,000 draws, 216,133 distinct pairs, 220,446,870 nonpadding and 365,802,944 padded positions, and 28,759,422 target tokens. Of the 384,000 additional draws, 32,701 were previously unseen pairs and 351,299 were repetitions. Both runs had the same example stream. These are single-seed comparisons.

| Parameters | Calibration / held NLL | Exact / head | ID P/R % | Parsed / safe | Audited applicable / changed | Direct + post | Extra over 74 |
|---|---|---|---|---|---|---|---|
| 11.33M | .62245 / .65890 | 15 / 154 | 11.0 / 5.9 | 491 / 438 | 91 / 72 | 17 + 11 | 5 |
| 38.24M | .62273 / .67060 | 8 / 138 | 8.8 / 5.3 | 494 / 420 | 92 / 75 | 12 + 14 | 0 |

Both added four total proofs versus their own 12,000-step run. The descriptive intervals for the differences include zero. At matched extended data the larger model gains ten and loses twelve versus reference, for a net −2/512 [−2.49,+1.54] pp. Calibration losses converge while the sign of the held-out loss gap reverses. The larger model's training loss still falls faster but its lower training loss does not translate to stronger coverage. Extra updates appear useful for applicability. Repeating this small pool has yet to separate larger capacity from the reference on proof success.

The extension cost 0.1910 and 0.4289 exclusive hours respectively, with loop times 655 and 1,496 seconds. Total E14 including the initial v1 reference reached 1.9314 hours before E12 and v1 large. Main extension evaluation took 5,186 CPU seconds and its transition audit took 229. CPU decode + summed compiler seconds are 57+1262 for the reference and 140+1264 for large. The reference thus spends about 264 seconds per extra verified theorem. The larger model has no finite cost per incremental proof at this operating point.

### Rate sensitivity · registered after the main extended readout

At 38.24M on v2 the two rates differed by only 0.00071 calibration nats. Evaluate all three other seed 17 checkpoints on the same 512 roots with identical diagnostics, audits and follow-up. This includes both 12,000-step arms at 0.0003 and the 3,556-step fit at 0.001. Retain the original selection and paired results unchanged. No extra training or model selection on this panel. This is a separate, post hoc comparison of sensitivity to the optimizer schedule.

### Rate sensitivity results and paired follow-up

| Seed 17 alternative | Held NLL | Exact / head | ID P/R % | Parsed / safe | Audited applicable / changed | Direct + post | Extra over 74 |
|---|---:|---|---|---|---|---|---|
| 11.33M .0003 | .69475 | 10 / 132 | 11.7 / 6.4 | 491 / 436 | 70 / 57 | 11 + 11 | 3 |
| 38.24M .0003 | .67366 | 11 / 142 | 10.5 / 5.7 | 484 / 416 | 77 / 60 | 12 + 14 | 4 |
| 38.24M short .001 | .83740 | 4 / 103 | 6.3 / 3.2 | 414 / 386 | 27 / 20 | 3 + 6 | 1 |

The seed 17 matched-data difference flips from −2 proofs to +4 when switching both full runs to .0003. The latter gains 12 and loses eight, interval [−0.85,+2.41] pp. The short model still loses 13 versus the alternative reference. The unselected rate is worse on calibration but improves held loss at 38M. Keep the original primary comparison. CPU evaluation and audit took 8,725 CPU seconds total. Cost estimates for the three checkpoints were 454, 374 and 1,249 decode plus summed check seconds per extra proof.

Complete the missing half of the two-rate grid at seed 29 on v2. This is an exploratory follow-up motivated by the reversal. Train reference and large at .0003 and compute at .001 with the original seed 29 streams. Expect 0.38 GPU hours under the same cap, after charging both v1 turns. Require 1,800 guarded seconds remaining before queueing. Compare the unselected arms separately, making **no** post hoc rate selection or changes to the original seed 29 readout.

### Alternate rates replicated at seed 29

| Seed 29 alternate | Held NLL | Exact / head | ID P/R % | Parsed / safe | Audited applicable / changed | Direct + post | Extra over 74 |
|---|---:|---|---|---|---|---|---|
| 11.33M .0003 | .70991 | 7 / 126 | 10.7 / 5.6 | 486 / 433 | 60 / 51 | 6 + 13 | 1 |
| 38.24M .0003 | .67464 | 12 / 142 | 10.8 / 5.7 | 485 / 433 | 85 / 69 | 11 + 16 | 4 |
| 38.24M short .001 | .84018 | 1 / 93 | 6.4 / 2.7 | 367 / 331 | 11 / 8 | 2 + 5 | 2 |

At the lower peak both seeds favor the larger matched-data fit (26 vs 22 and 27 vs 19). On the second seed 12 gains and four losses give +8, file interval [0.00,3.13] pp, exact two-sided discordant-pair p=.077. Audited progress is 80 vs 57, interval [0.80,7.96] pp. Larger and smaller models both retain modest coverage relative to the name-based control. The main .001 fits favored 11M on both seeds. At the lower rate the 38M advantage is partly explained by weaker 11M prediction and partly by stronger 38M results. It is unsafe to infer a scaling law by picking the best rate on the reporting panel. The alternate comparison was chosen after the seed 17 reversal and uses the same roots. The short larger fits are weak at both rates.

Seed 29 standalone decode plus cold checks per incremental proof were 1,785 / 488 / 663 seconds in row order. CPU load and shared caching affect these figures. The new three-fit ticket took .3778 exclusive hours. Decoding and evaluation including audited transitions cost 10,536 CPU seconds. Cumulative charge 3.1854 hours through this fit. The next sampled evaluation and E17 share the balance.

### Declaration token sensitivity · 19 December 22:05 UTC

The original grammar rejected the declaration name as a whitespace-delimited word. The secondary token-aware audit also catches identifiers next to punctuation, even when a name denotes a different declaration or is unused. E14 had eight flagged successes and E17 had one. Six distinct combinations of prefix, modified tactic and finisher remained after dropping all such arguments from simp lists. All six verified twice under the original postlude decision using clean source prefixes. This is a diagnostic counterfactual. No additional proof credit for rewritten actions.

Exclude the flagged outputs entirely as a sensitivity analysis. At .001 the 11M and 38M matched-data totals become 23/25 and 22/14 over seeds 17/29. At .0003 they become 22/17 and 25/27. The direction still reverses by rate at both seeds. The tuned short compute pair becomes 11/3 and the doubled-budget counts become 28 versus 25. V1 is unchanged. At site 477, removing flagged actions also removes one apparent incremental win for the original 11M seed 17 and 38M seed 29 under .001, as well as the shorter 38M seed 29 fit. Retain a strict secondary readout for prospective E19–21 reports.
