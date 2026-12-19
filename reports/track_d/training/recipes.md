# E17 · Matched curriculum and optimization audit

Frozen before fitting. Compare the same AdamW reference family at 11,331,200 and 38,236,160 parameters. Seed 17 only. This is a short curriculum screen, independent random initialization for each fit with identical initial tensors within each size. No teacher data. Same v1 alphabet, tied embeddings, context 512, batch 32, fixed padded length 512, BF16, clipping at one, weight decay .1, betas (.9,.95). Keep one learning-rate recipe for every arm. Use peak .001, linear warmup over 5%, cosine to one tenth and fresh AdamW state per stage. Resetting at the stage boundary for **every** arm controls for optimizer history. Each fit uses 4,800 steps and 78,643,200 padded positions. This does not match exposure across objectives or FLOPs across sizes.

| Arm | First 1,600 updates | Final 3,200 updates |
|---|---|---|
| T | v2 action imitation | v2 action imitation |
| B | 16 v2 action examples, eight complete body examples, eight kernel dependency examples per batch | identical v2 action imitation |
| C | shuffled formal language blocks of 512 next-token positions, without replacement within each pass | identical v2 action imitation |

Use token-mean loss over all unmasked targets. Keep T and B's shared examples identical. The B treatment changes type, length and fraction of labeled tokens together. A positive effect requires subsequent separation of the contributions. C sees 26.21M next-token targets from 16.32M distinct stream positions, with repeated material. B and C are drawn only from the [screened formal pool](bottlenecks.md). This stage does not expose the student to external competition problems. The earlier E14 fits have different budgets and schedules.

Measure total gradient norm before clipping on every update, clipping frequency, update-to-weight RMS ratios on tied embeddings and representative early/middle/late blocks, activation and residual statistics, NLL on the same action calibration and fixed training examples throughout, and loss on a held-out action panel after fitting. Record full token counts, peak allocation, elapsed compute and hardware contention. Include initial and boundary measurements. Separate language and supervised losses. Use the E14 512-site panel, grammar, control union, audited intermediate transitions and verified readouts. Measure how much truncation removes, and score the same targets with different context lengths. Report reasoning and capacity effects as exploratory. This screen does not choose a recipe using a test split.

Run only within the remaining four-hour investigation allowance under the common protocol, including the E14d generation ticket. Reserve a shutdown buffer. Use paired completion at a size before comparing treatments. If cost requires shortening or changing the schedule, record the decision before launch. Do not extend the cycle.
