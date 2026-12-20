# D1-E19 · What transfers from formal pretraining?

Follow-up at **11,331,200 parameters only**. The E17 final pilot suggested a large applicability difference. Three possible sources are the number of loss terms, the kinds of text used and the number of distinct blocks. Keep 1,600 first-stage updates, batch 32 × 512, identical optimizer reset and 3,200 supervised updates. The supervised tail is exactly paired within each seed. No new capacity experiment. No external or teacher text. Freeze before additional fits.

| Arm | First stage | Contrast |
|---|---|---|
| T | Existing action-only loss | Reference |
| G | Same T contexts with all nonpadding next tokens supervised, including goal and separator | Does supervising prompts alone help? |
| C | Formal source blocks, all labels | Replicate E17 |
| S | Same C contexts with uniformly subsampled labels, exactly as many as T **on every update** | Does C require dense labels? |
| R | Random quarter of distinct C blocks reshuffled after every pass, all labels | What is the cost of repetition? |
| H | Shuffled v2 goal, separator, action and end tokens packed into the same number of distinct blocks as C, same block draws, all labels | Do we need original source beyond a dense stream of goals and actions? |

Keep sequence boundaries as tokens inside H and C, with no attention reset within each block. H discards only the final incomplete sequence of positions when cutting the stream at the C budget. The packed H stream may contain goals truncated as in T. R samples blocks, not declarations, and repeated text can occur across distinct blocks. S resamples label positions independently on each exposure. Its estimator has different variance. G preserves T padding. H differs from C in source, order, separator usage and emphasis on first and intermediate states. Interpret these as practical interventions. Goal coverage, unique raw theorems and effective information are not matched by equal label counts.

Reuse the existing pilot T and C at seed 17. Fit the four controls at seed 17 and all six arms with seed 29 and fresh paired draws. Keep the same calibration, final development sites, greedy decoding and replay as E17. Primary diagnostics are audited applicability and changed open states. Primary utility is verified success with the fixed finisher and number outside the expanded symbolic union. Include exact identifiers, syntax, direct closures and NLL. Use paired file bootstrap comparisons within seed. Report both seeds even if they disagree. The pilot prompted this design and is exploratory. Repeated use of development sites limits generalization claims.

Estimate 10 × 145 seconds on the L40S plus overhead, split into two coordinated turns. Budget up to 30 minutes per turn, with no extension if blocked. Estimate 4–5 CPU wall hours at six cores including Lean. Continue D0 and existing verifications. This single-size objective study leaves the E14–17 capacity investigation closed.

## Schedule audit

The CPU audit checked all 3,200 first-stage batches across the two seeds. T and S have exactly 1,924,100 and 1,913,261 labels at seeds 17 and 29 respectively. G has 14,639,904 and 14,701,992. C, R and H each have 26,214,400. C and S use 31,884 distinct blocks, R uses 7,971. H samples 56,610 and 56,623 distinct action rows from the v2 pool before cutting to the same 31,884-block limit. T and G have 45,771 and 45,803 distinct rows. G changes labels only. S leaves all C inputs intact. The audit confirmed the exact same tail within seed. Identifier exposure in evaluation counts explicit supervised action rows only. The H stream still contains action text and can expose identifiers.

### Amendment before launch

At 21:12 UTC the cumulative budget changed to twelve hours and reopened paired width comparisons. All E19 GPU costs now count toward that limit, including reused E17 runs counted once. No change to E19 arms, selection or evaluation. The live D0 chain calls the two seed tickets after Distill draw 2, with a post-series fallback that skips completed work.

## Results · 20 December 00:09 UTC

Development only, 512 sites each time. NLL scores the same 484 short eligible reference actions. Cal uses FP32 CPU evaluation after fitting, so the last decimal can differ from the BF16 training probe. Exact match counts full action equality. Argument P/R are percentages. Strict excludes declaration tokens even next to punctuation. New is incremental over the 74 symbolic solves and is the same before and after this filter. Total includes the fixed finisher.

| Seed | Arm | Cal | Dev NLL | Exact | P/R % | Parsed | Applicable | Changed | Direct | Total | Strict | New |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 17 | T | .753 | .807 | 3 | 6.6/3.2 | 427 | 30 | 19 | 6 | 10 | 10 | 0 |
| 17 | G | .702 | .749 | 7 | 7.5/4.2 | 463 | 39 | 32 | 5 | 9 | 8 | 0 |
| 17 | C | .678 | .714 | 9 | 8.4/4.2 | 462 | 65 | 54 | 9 | 17 | 16 | 2 |
| 17 | S | .746 | .788 | 3 | 6.4/3.3 | 428 | 25 | 19 | 4 | 10 | 10 | 1 |
| 17 | R | .691 | .731 | 7 | 6.8/4.5 | 488 | 50 | 40 | 8 | 14 | 13 | 1 |
| 17 | H | .690 | .727 | 7 | 8.8/4.2 | 404 | 48 | 39 | 5 | 10 | 10 | 1 |
| 29 | T | .776 | .832 | 3 | 7.3/3.7 | 465 | 45 | 32 | 7 | 12 | 12 | 1 |
| 29 | G | .696 | .740 | 5 | 8.4/3.9 | 442 | 54 | 44 | 8 | 13 | 12 | 1 |
| 29 | C | .678 | .718 | 7 | 10.0/4.7 | 456 | 74 | 56 | 14 | 26 | 26 | 5 |
| 29 | S | .747 | .794 | 9 | 8.4/4.3 | 432 | 43 | 33 | 9 | 16 | 16 | 3 |
| 29 | R | .685 | .724 | 8 | 9.0/4.7 | 438 | 54 | 47 | 6 | 19 | 19 | 1 |
| 29 | H | .687 | .729 | 11 | 10.2/4.0 | 451 | 73 | 57 | 9 | 22 | 21 | 2 |

### What seems to transfer

* C versus T gained 35 / 29 applicable actions. At seed 29, 54 sites gained and 25 lost applicability. The paired 95% file-bootstrap interval on the difference was [2.19, 9.25] percentage points. The 14-proof net gain comprised 20 gains and six losses, interval [.76, 5.04] points. Seed 17's corresponding proof interval included zero. Only two and four net gains survive comparison to the symbolic union at the two seeds.
* **Label density matters here.** C and S receive identical inputs, but different numbers of loss terms. C gained 40 / 31 applicable actions, intervals [4.36, 11.75] and [3.41, 8.81] points. It added seven and ten total proofs. Both proof intervals touched zero. T and S have identical counts of targets per update and were close in applicability. Subsampling labels also changes gradient variance.
* **Distinct source matters even with dense labels.** C versus repeated-quarter R gained 15 / 20 applicable actions, intervals [.21, 5.58] and [.62, 7.10] points. Proof deltas were +3 / +7, with intervals crossing zero. Only one reduced-source sample per seed. This is evidence for testing a larger training pool.
* Simply predicting the T prompts in G gained nine applicable actions in each seed but changed strict proofs by −2 and zero. C versus equally dense packed-goal H gained 17 / 1 applicable actions and 7 / 4 total proofs. Neither proof interval excluded zero. The data do not isolate a unique advantage for original mathematical source text. H can repeat future demonstration prompts. E23 corrects that exposure. Restrict conclusions to this training recipe. The 512 sites are reused and the intervals exclude optimizer uncertainty.

Four new seed-17 fits and six seed-29 fits cost .4085 GPU hours, with the earlier T/C pair charged once in E17. Fit loops averaged roughly 144 seconds. New evaluation used 7,574.72 / 10,186.80 CPU seconds including audits, with wall times of 1,399.10 / 1,903.54 seconds. Cached E17 replays are excluded. For seed 29 the analogous C versus T loop costs were 145.1 / 143.0 seconds, giving 29.0 / 143.0 training seconds per incremental site over controls on this panel. The denominator is tiny, with no allowance for training seed variance or deployment cost.
