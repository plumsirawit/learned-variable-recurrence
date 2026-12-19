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
