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

The fixed schedules yield 1.924M / 3.611M / 26.214M first-stage targets in T / B / C, then 3.830M targets shared exactly, from 81,977 unique pairs in the second stage. Compare action cross-entropy after each 400 steps on the same 362 short calibration actions and 256 examples drawn from the eventual shared stage. The latter panel is prospective before that stage, and sampled from in-schedule training examples at the end. Exclude padding from activation measurements. Keep separate stage-one weights to measure whether the common imitation tail erases proof generation. As a secondary readout, check whole responses at both stages within the same 128-token greedy budget. Permit only sequences of separately accepted tactic lines, with no admission, declaration references, unsupported syntax or commands. Replay all candidate successes twice. Count these separately from single actions and the finisher. No model selection from this readout.

## Optimization results · 19 December

![Calibration NLL and gradient clipping](recipe_curves.svg)

[Per-window loss and gradient records](recipe_curves.tsv) and [per-block probes](recipe_probes.tsv) record training. Gradient norms precede clipping. Optimizer updates include weight decay. Probe gradients are sampled before clipping and output RMS excludes padding. The training panel and calibration panel differ in example difficulty. Do not interpret their raw gap as a generalization estimate.

| Size | Arm | First-stage calibration | Final train | Final calibration | Clipped first / second | Padded positions/s | Peak allocated GiB |
|---|---|---:|---:|---:|---:|---:|---:|
| 11M | T | 1.034 | .795 | .753 | 22.1% / .9% | 551,550 | 3.00 |
| 11M | B | .985 | .771 | .745 | 12.1% / 3.4% | 550,673 | 3.00 |
| 11M | C | 1.614 | .683 | .678 | 4.9% / 14.9% | 545,297 | 2.99 |
| 38M | T | 1.002 | .784 | .754 | 16.9% / .2% | 239,311 | 5.74 |
| 38M | B | .875 | .737 | .726 | 9.9% / .1% | 239,574 | 5.74 |
| 38M | C | 1.725 | .646 | .661 | 5.9% / 3.1% | 237,832 | 5.76 |

Training throughput includes in-loop evaluation. Exclusive GPU charge was 439 and 1,006 seconds. Total E14–17 size investigation cost including the sampling ticket reached 3.7879 hours. No additional size fits are scheduled. Padded positions match. Nonpadding exposure was 44.03M / 43.46M / 55.60M and labels 5.75M / 7.44M / 30.04M in T / B / C. Formal pretraining gives the largest calibration benefit, but also supplies 5.22 times the labels of T.

A shift to imitation after C clipped 389 of the first 400 updates at 11M and 96 at 38M. The later recovery is visible in the curves. Clipping alone does not explain the larger T model's weaker transfer. At the final T step the first QKV matrix moved by .076% and .070% of its RMS at 11M and 38M, yet the final block's output RMS was 4.95 versus 15.50. Corresponding C values were .0705% and .0705%, with RMS 3.96 versus 13.69. These are snapshots on matched inputs, sensitive to the particular batch. All six fits finished without a nonfinite diagnostic.

## Width and initialization

After seeing the activation gap, repeat the first T batch in FP32 on CPU with fresh seeds 17, 29 and 41, using zero optimization steps. Hold the eight attention heads fixed as in the actual comparison. As a diagnostic only, multiply QKV, gate/up and projection initial weights by √(320 / width), and down weights by √(864 / hidden), retaining the reference residual depth factor and tied embeddings. A 512-wide nine-layer bridge separates much of the width change from depth. Head dimension changes with width.

| Width × depth | Adjusted | Last output RMS | Logit RMS | Initial NLL | Gradient norm |
|---|---|---:|---:|---:|---:|
| 320 × 9 | no | .0724 | .362 | 6.312 | 25.71 |
| 512 × 9 | no | .1273 | .457 | 6.315 | 31.71 |
| 512 × 9 | yes | .0747 | .464 | 6.304 | 35.60 |
| 512 × 12 | no | .1312 | .449 | 6.344 | 36.16 |
| 512 × 12 | yes | .0768 | .462 | 6.341 | 40.50 |

Means across the three initializations. Fan-in scaling restores most of the residual RMS alignment while increasing the gradient norm. The tied readout still differs in logit scale. No evidence here that this adjustment would improve training. A future μP experiment would need to address the readout and optimizer parameter groups and check updates across widths. Keep AdamW reference results unchanged.
