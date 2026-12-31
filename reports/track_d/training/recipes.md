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

## Final 512-root readout · 21:23 UTC

Seed 17, development only. NLL covers 484 eligible reference actions. The rest of the counts use all roots. P/R is argument identifier precision and recall. Parsed includes syntactically accepted failures. Applicable means a clean direct proof or an independently confirmed open state. Changed counts only confirmed open states whose printed goal changed. Neither necessarily indicates progress toward a solution. Post is additional closure with the common finisher. New counts sites beyond the 74-site union of fixed and name controls, also 74 after adding the skip control.

| Size | Recipe | NLL | Exact / head | P/R % | Parsed | Applicable | Changed | Direct + post | Total | New |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 11M | T | .8069 | 3 / 105 | 6.62 / 3.22 | 427 | 30 | 19 | 6 + 4 | 10 | 0 |
| 11M | B | .7884 | 4 / 104 | 7.91 / 4.22 | 433 | 29 | 21 | 5 + 6 | 11 | 1 |
| 11M | C | .7141 | 9 / 131 | 8.36 / 4.17 | 462 | 65 | 54 | 9 + 8 | 17 | 2 |
| 38M | T | .8009 | 2 / 112 | 7.75 / 3.91 | 421 | 33 | 27 | 3 + 7 | 10 | 1 |
| 38M | B | .7627 | 2 / 110 | 7.58 / 4.00 | 443 | 31 | 22 | 7 + 4 | 11 | 0 |
| 38M | C | .6978 | 3 / 120 | 8.34 / 4.22 | 436 | 39 | 32 | 5 + 4 | 9 | 0 |

C minus T at 11M added 35 applicable and 35 changed states. Descriptive paired 95% file-bootstrap intervals in percentage points were [3.42, 10.58] and [3.84, 10.24]. The seven-proof difference had interval [−.19, 3.01]. At 38M the corresponding counts were +6, +5 and −1, with intervals [−2.04, 4.53], [−1.78, 3.80] and [−1.81, 1.42]. Comparing C widths directly, 38M had 26 fewer applicable actions [−7.96, −2.49] and eight fewer proofs [−3.09, −.20] despite lower action loss. Intervals cover site sampling only. They exclude seed uncertainty and multiple comparisons. Replicate before inferring any interaction.

The stricter whole-response filter gave 6 / 5 / 8 and 3 / 7 / 5 direct wins, zero multiline. The single discrepancy was 11M C at site 397. The token-aware filter caught the short declaration name next to punctuation. Both cold Lean checks reported the expected theorem and allowed axioms, with that simp argument unused. The name control had already closed it by omitting the argument. Excluding all such mentions reduces 11M C to **16 verified with finisher, still two new**, with other model and control counts unchanged. Keep both the frozen readout and sensitivity result. Audit prospective arms for the same issue.

CPU final evaluation and audit used 6,339.69 and 8,284.29 CPU seconds at 11M and 38M respectively. Wall times were 1,175.88 and 1,604.42 seconds. C training loops took about 144 and 331 seconds. Dividing by total verified sites gives 8.5 and 36.7 training seconds per proof on this panel, or about 72 seconds per incremental site at 11M with undefined marginal cost at 38M. These are amortizations of a single fit, excluding tuning, inference and replay. They do not estimate serving cost.

[Label density controls](density.md) and [tuned paired replication](../scaling/pretrain.md) address whether exposure and optimizer settings explain the outcome. This evidence alone does not support a larger pilot.

## Stage-one readout before the common tail

Same 512 sites and 128-token greedy response limit. No new optimizer selection or adaptation. Direct and follow-up successes count separately. The pure formal C stream contains no goal separator, so direct tactic prompting is out of distribution.

| Width | Recipe | Dev NLL | Parsed | Applicable | Changed | Direct + post | New | Multiline candidates / replayable / verified |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 11M | T | 1.088 | 335 | 14 | 7 | 4 + 1 | 0 | 0 / 0 / 0 |
| 11M | B | 1.029 | 391 | 13 | 9 | 2 + 1 | 1 | 14 / 7 / 0 |
| 11M | C | 1.403 | 0 | 0 | 0 | 0 + 0 | 0 | 74 / 0 / 0 |
| 38M | T | 1.053 | 342 | 10 | 9 | 0 + 8 | 0 | 0 / 0 / 0 |
| 38M | B | .922 | 378 | 9 | 7 | 1 + 2 | 2 | 36 / 25 / 0 |
| 38M | C | 1.441 | 0 | 0 | 0 | 0 + 0 | 0 | 69 / 0 / 0 |

The common tail eliminated the multiline outputs of B. None of its 32 early replayable multiline candidates had verified, so this is a change in format without evidence that usable whole proofs were lost. C first gave no parseable single actions and no allowed multiline responses, yet had the best final NLL at both sizes. This supports comparing pretraining followed by task adaptation. It does not establish that the chosen format can transfer mathematical reasoning. The 38M B arm went from two novel wins to none, even though it gained overall closures. Small numbers preclude a claim of forgetting. Early checks used 4,703.54 and 7,038.73 CPU seconds including transition audits. No declaration-token exclusions apply to the early wins.
