# D1-E9 · Human example diversity versus repetition

Freeze before fitting. Keep 11,331,200 trainable parameters including 173,760 tied embeddings. Compare the v1 and v2 human-only pools at identical updates, batch size, precision, alphabet, context and draw count. The v1 arms are the E7 checkpoints. For v2 repeat both T and J, each with the same two learning rates as E7. Use the v1 alphabet including lossless fallback. Do not add new vocabulary items. Use the same initialization and draw seed and the E7 calibration panel. The exposure unit is an example. Report effective and padded tokens and measured time, since these can change with example lengths.

Use the same 453 E5 residual roots for all arms. Compare one greedy and seven stochastic draws at temperature 0.8, no recycling. Evaluate cumulative coverage at 1, 2, 4 and 8 slots. Each candidate uses the same action language and fixed finisher as E8a. A positive must replay in isolation with a named axiom audit. Charge repeated proposals to the slot budget. Record actual compiler work when exact duplicate checks are shared. Use lexical retrieval over all eight E5 slots and a simple eight-action portfolio (skip, simp, ext, rfl, omega, linarith, ring, fun_prop) with the same postlude as controls. Report coverage over their union. The lexical slate comes from the v1 corpus. Add a v2 lexical slate for the increased-data comparison. Preserve identical splits and do not include privileged human diagnostics in any arm.

**Interpretation.** One seed, reused development panel. Even a unique solve requires a paired seed and fresh roots before an efficacy claim. Ignore train loss differences as evidence of additional solving power. The predeclared E7 NLL selector cannot choose a model by its performance on these roots. Different measurement implementations can change nearly tied greedy outputs. Track them explicitly. No use of test or reserved files.

Exposure audit before fitting. At 384,000 draws, v1 uses 87,161 distinct examples (of 88,243) and v2 uses 183,432 (of 223,421). Nominal passes fall from 4.35 to 1.72. The most sampled example occurs 17 versus 10 times. Expected v2 exposures are 110,096,276 nonpadding positions, 14,383,718 action tokens including EOS and 182,841,472 padded positions. The change from v1 is +0.89%, −0.42% and −0.16%, respectively. The runner checks all three totals at completion.

E9 uses 32 GiB address space per single-threaded compiler after the E5 support sensitivity check. The same verified scripts and policy apply to all arms. Eight hypotheses per root use seed 20261220 plus batch offset, eight roots per batch in original order, no top-k or nucleus filter. Use FP32 cached inference. Validate variable-length masking against individual dense forwards.

## Common control scores

Of 453 residual goals, fixed portfolio adds 0/1/2/2 at prefixes 1/2/4/8. The v1 lexical slate adds 3/4/6/6, the expanded v2 slate adds 4/4/6/6. The full control union adds eight. Unique first-action advantage from additional human data is currently one goal. The lexical eight-call slates each contain one solve absent from the other. Compare at equal slot budget only. These checks share precomputed identical action results, so actual wall expenditures depend on run order. The combined processing took 19,499 CPU seconds and 4,945 wall seconds.

### v2 calibration and proposals

T reached .65851 and .64925 nats per action token at .0003 and .001. J reached .63435 and .61837 respectively. Both selected .001. J jointly predicts the visible input at weight .25 alongside action imitation. Its two fits cost 0.1915 GPU hours. A further 0.0421-hour ticket generated 3,624 proposals per arm. In order v1 T, v1 J, v2 T, v2 J the outputs used 146,684 / 150,934 / 148,759 / 152,611 tokens with 54 / 39 / 64 / 64 length stops. Generation took 35.26 / 34.32 / 35.43 / 35.02 s. Await independent verification before interpreting these numbers.

### Eight-slot results on 453 residual roots

| Model | Verified @1 / 2 / 4 / 8 | Beyond control union | Unique among all seven arms | Unsupported slots | Cold + replay s |
|---|---|---:|---:|---:|---:|
| v1 T | 3 / 3 / 4 / 8 | 8 | 1 | 1,304 | 5,546 |
| v1 J | 1 / 2 / 4 / 10 | 10 | 2 | 1,371 | 5,787 |
| v2 T | 10 / 12 / 15 / 16 | 15 | 4 | 1,289 | 5,863 |
| v2 J | 6 / 6 / 11 / 21 | 20 | 5 | 1,331 | 5,613 |

Across one optimization seed and a single fixed sampling stream, the v2 minus v1 change was +8 T [0.21,3.46] pp and +11 J [0.68,4.29] pp with 3,000 file resamples. V2 J led T by five at eight slots but trailed at one. Their eight-slot difference is uncertain, J minus T [−0.23,2.53] pp. The original three controls plus all four students reach 36 distinct additions. CPU verification took 17,854 seconds combined, with cross-arm cache reuse. A single timeout in v2 J remains a failure. The new [sampling comparison](../scaling/sampling.md) adds the goal-name heuristic with the identical finisher. Keep the increased-data result specific to these pools, seeds, learning objective and attempt budget.
