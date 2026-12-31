# E46 · Earlier identifiers as input to free action generation

## Freeze before fitting or generation

The E37 near-name slate largely saturated with an exact spelling heuristic on the 256 new sites. E43 found that using apply can add coverage missed by simp. E45 recovered some missing names from earlier headers. Test whether a student can use this textual context in **free action generation**, without architectural changes. This is a paired input ablation at matched supervision. It cannot separate the impact of the E43 ranker from the other components of the list.

* Use the four E20 C parents also used by E37, twice each, with the same width-specific follow-up rates and E37 schedule stretched to 1,536 steps. Ordinary AdamW, fresh moments, clipping at one. Per 32 examples take 28 E45 human first actions and four E37 verified positive scripts stripped to the first action. Use the full 14,439 human pool and all 925 eligible paired sites. Sample without replacement in shuffled passes at the site level, choosing an eligible verified action uniformly each exposure. Match every example across widths and treatments per seed. No pairwise loss. Keep the entire v2 selection and protected-data screens. No E42, teacher or development action may enter fitting.
* **G** retains the existing visible goal. **L** prepends the fixed E45 interleaved list without displacing a single visible goal token. Use the existing position cap, full 32 × 512 padded shape, per-action-token cross entropy and no loss on the prompt. Do not select examples based on whether an inserted name matches the action. Log added context and unchanged action exposure separately. Compare validation action NLL also with the L list removed at inference, a distribution shift. Keep the unmodified architecture and the existing train-only alphabet.
* Use both previously opened E30 and E41 root panels only. Never read the remaining E27 sites, protected evaluations or E37 new panel for this experiment. Include one greedy action plus seven draws in the existing E24 order, with fixed E24 random streams. Run one stream at both seeds before deciding whether the guard can fit the second. No choice by proof outcome. Keep all empty, unsupported and invalid draws. Cold Lean with unchanged grammar, postlude, two successes and suffix confirmation. Report prefix coverage, matched unique calls, novel proofs beyond the original fixed symbolic union and beyond E33 plus E39 All 4 plus the two E43 full slates. Compare against the cost and complementarity of simply running E39 All 4. Greedy first-action NLL, missing argument hits and independent state transition checks are diagnostics. Compare both directions of size and context with file-cluster intervals.
* E37 measured about 67 / 150 s per four 512-step fits at 11M / 38M. Project about .19 h for all eight 1,536-step fits. E30 cost .90 h for 44 × 700 sites. A full 32 × 512 sites projects about .48 h, plus setup and uncertainty. Use four sequential family tickets for fitting and four per stream for generation, guarded within the remaining 12-hour total after E41. All D0 and E41 tickets retain priority. Do not start if the first full stream including fitting cannot be covered with a reserve. Continue CPU preparation and integrity checks separately.

## Exposure and training preflight · 14:38 UTC

At seeds 29 / 41 the paired variants scored 1,992,981 / 1,994,566 labels, including 141,970 / 142,205 from verified replacements. Of 15,513 rows including alternatives, 15,510 / 15,507 were seen. G used 10,120,660 / 10,122,184 nonpadding input positions and L used 14,786,854 / 14,787,343 out of 25,165,824 apiece. The extra 46% in nonpadding input is part of the treatment. Every example had identical action labels and an intact goal suffix. The rates are .0001 / .00003 at 11M / 38M. All parent hashes matched.

The all-action training extension scores every label in all 32 rows. Seven CPU tests for the original pairwise path and the new objective passed, including interrupted and resumed weight equality. Run `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.context_supply`, then `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.context_adapt preflight`.

## Generation preflight

The two original site digests matched. 474 / 466 of the 512 sites per panel have a nonempty prefix. They gain 49,686 / 48,254 encoded positions in total, without losing any visible goal positions. The serialized prompts bind the site, initial goal and prefix. G ignores the prefix. In L the prefix is added only when calling the decoder. Verification reconstructs actions against the original file, with no artificial premise injected into Lean.

Run `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.context_draws build` then `bash track_d/context_series.sh run` and `bash track_d/context_series.sh verify` separately. Require over 2,700 remaining seconds after E41 before the first fit. Start the second generation stream only with more than 1,600 remaining seconds after completing the first. Four sampling tickets per stream cover two panels and two treatments per family. Each ticket has an internal 480-second stop and a 550-second minimum remaining admission. Preserve all lock charges. Use the existing stop and pause sentinels.

### Diagnostic freeze

On the first decoding stream only, measure reference-action NLL in CPU FP32 with the same 127-position target cap, as well as NLL on L with the list stripped. Use the same human labels for G and L. Count greedy predicted and matched argument tokens with multiplicity against the original visible goal. Separately count matches absent from that goal and exact spellings among the supplied names. Keep empty actions in denominators. Reference equality is diagnostic as alternative correct tactics exist.

Use the original rollback probe on unique greedy actions at each site after excluding declaration mentions and unsupported headers. Only allowlisted actions execute. Count successful parses conservatively, omitting internal errors, timeout sites and empty proposals. Require an independent ordinary open-goal report on every apparent changed state. Report overlap with the independent full-script successes of the first slot. These measurements cannot confer proof credit. Freeze before E46 computation. Higher first-action recovery alone is insufficient to choose a method.

## Fit and generation recovery · 16:59 UTC

All eight adaptations completed in four uncontended tickets totalling .1799 GPU hours. The initial pilot-29 decoding request stopped before emitting a batch. The statistics-only adaptation summary omitted the alphabet hash that the base-training summary normally provides. Charge .0007 GPU hours to the failed ticket, CPU unmeasured. For these adaptations the decoder now requires exact equality between saved statistics and the receipt, the all-action objective and a matching alphabet checksum in the immutable checkpoint specification. All eight actual checkpoints passed CPU preflight along with ten regression tests, including deliberate checksum and receipt changes. Relaunched from the original seed and first prompt using the same completed weights at 16:59:33 UTC.

## E46 outcome · Both development panels

Retrieved names helped free action prediction, applicability and closure. They **did not improve coverage beyond the larger retrieval portfolio** in these runs. A useful interpretation is that learned generation can recover some of the cheap retrieval wins earlier. An improvement over the budget-matched search with that retrieval available is the more demanding target.

### First proposals

Each row sums 2,048 observations from two 512-site panels and two training seeds. Use stream zero only. NLL is averaged over eligible action labels. Applied is a successful rollback probe including unchanged goals. Open requires a changed state and an independent ordinary unsolved-goals report. Verified credits only fully confirmed scripts. New hits are exact human argument tokens supplied by the list and missing from the visible goal, using the same list-based classification even for G.

| Policy | NLL | Parsed | Applied | Open | Open then verified | Verified | New hits / predicted |
|---|---:|---:|---:|---:|---:|---:|---:|
| 11M G | .7084 | 1,908 | 424 | 341 | 67 | 121 | 28 / 96 |
| 11M L | .6453 | 1,917 | 486 | 381 | 78 | 146 | 90 / 602 |
| 38M G | .7008 | 1,960 | 460 | 369 | 70 | 127 | 25 / 89 |
| 38M L | .6354 | 1,947 | 517 | 415 | 84 | 148 | 78 / 494 |

There were 682 supplied missing human tokens per row. Supplying names increases recall, with a large increase in unmatched copy attempts. Alternate actions can also be correct. Of all 6,774 missing human arguments, exact matches rise from 72 to 117 at 11M and from 83 to 121 at 38M. Removing the list at inference raises L NLL to .7182 / .7031. The name intervention improved independently confirmed open states in seven of eight panel, width and seed comparisons. The exception was additional 11M seed 29, down four. The smaller reference did not clip in the recorded fitting windows. At 38M G / L clipped 54.3% / 44.5% and 63.3% / 56.9% at the two seeds. The larger L policy produces more applicable first proposals but only two more verified outcomes than smaller L in this table.

### Eight attempts

The table sums over both sampling streams. Each row therefore contains 4,096 observations including repeated cases and duplicate greedy first draws. The broader comparison uses a union of 242 sites across both panels. The original comparison uses 149 sites. Neither is a matched-cost control here. See [E47](../scaling/integrated.md) for a direct search budget comparison.

| Policy | k1 | k2 | k4 | k8 | Extra over original | Extra over broader | Calls | Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 11M G | 242 | 300 | 371 | 454 | 73 | 15 | 19,497 | 1,326,830 |
| 11M L | 292 | 350 | 409 | 509 | 108 | 10 | 19,045 | 1,327,317 |
| 38M G | 254 | 312 | 379 | 471 | 88 | 17 | 18,745 | 1,302,288 |
| 38M L | 296 | 358 | 418 | 520 | 111 | 16 | 18,270 | 1,312,249 |

L minus G at eight slots gained on 15 comparisons and tied on one. The mean improvements per 512 roots were 6.88 and 6.13 at 11M and 38M. When truncating both policies to the same number of distinct eligible checks per site, the mean differences were 5.50 and 6.13. The matched-call file intervals exclude zero on only three of these 16 comparisons. The width contrast with L was +2, −4, −8, −3 on main, then +8, +9, +7, 0 on additional, at fixed eight slots. Every corresponding matched-call interval includes zero. Do not treat streams from the same fit as independent evidence.

### Resources

Four training tickets took .1799 GPU hours, eight generation tickets .4934, and the failed pre-sampling check .0007. Total .6740 exclusive GPU hours. Peak generation allocations stayed below 1.38 / 2.68 GB. Verification consumed 150,434.84 CPU seconds, greedy transition checks 4,913.01 and likelihood 6,700.09. The eight reports contain 1,651 suffix checks counting repeated scripts across reports. All passed. The full timings and intervals are in the [arm](context-arms.tsv) and [paired](context-pairs.tsv) tables from `THREADS=1 CORES=12 bash track_d/cpu.sh track_d.free_table context arms` and `pairs`.
