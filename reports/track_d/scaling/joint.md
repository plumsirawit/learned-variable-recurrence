# D1-E23 · Unique blocks, repeated exposure and capacity

Proposed before E19 readout. Prepare the pools now. Decide on execution after E19 and standard calibration. Use only the earlier screened Mathlib data. Distinguish more distinct positions in one representation from adding new mathematical sources. The additional goal stream represents existing training theorems and intermediate states. It may repeat strings, especially binders, goals and tactic templates.

## Layout

Use the same training-only alphabet and 512-position dense language objective. C is the exact E17 formal source. H is the E19 packed v2 human goal and action stream extended in the same random row order. The H prefix must agree byte for byte with E19. Use two paired stream seeds, 29 and 41. Each condition ends in the exact 3,200 action-only steps from E19 or its seed-41 schedule. Preserve the optimizer reset and width-specific C rate selected on seed 17. No new tuning using proof outcomes.

| Condition | Dense positions | Distinct source positions available | Distinct packed goal positions available |
|---|---:|---:|---:|
| Short C, from E20 | 26,214,400 | 16,324,608 | 0 |
| Repeated C | 104,857,600 | 16,324,608 | 0 |
| Narrow mixture | 104,857,600 | 4,081,152 | 12,243,456 |
| Broad mixture | 104,857,600 | 16,324,608 | 48,973,824 |

Mixture batches use eight source and 24 packed goal blocks. Narrow uses a random quarter of each broad stream, preserving the narrow subset across cycles. Sample without replacement within each pass, reshuffle at wrap, keep training updates and target counts equal. Use one schedule per seed across widths. Compare narrow versus broad to isolate distinct positions at a fixed mixture. Compare repeated C versus narrow to change composition at equal distinct positions. Compare short versus repeated C to isolate additional training on a fixed pool with a stretched cosine schedule. Comparing repeated C to broad changes two axes together.

Each main fit costs 9,600 updates × 16,384 padded positions. Compare matched training data at both widths, then consider 32,394 steps at 11.33M on the broad pool, with the same tail, against 9,600 steps at 38.24M. That approximately equalizes padded 6ND including the common supervised tail. The longer treatment spends all additional steps on pretraining. Report attention overhead and actual device seconds separately. An equal wall-time comparison would need a different duration. Never claim that all the dense labels are unique.

At E17 throughput the full short matrix of three new arms, two seeds and two sizes would cost approximately 5,700 seconds plus overhead. Both elongated small fits would add about 1,950 seconds. Reserve time for independent replay and multistep evaluation. Prioritize the higher-information contrasts or stop if estimates change, and record any changes before inspecting their proof outcomes. All GPU work counts toward the cumulative medium budget.

## Pre-fit exposure audit and design correction

At both seeds every source or goal block had a distinct 512-token input. At aligned 32-token windows, the narrow mixture retained 490,313 / 490,076 distinct spans and the broad mixture 1,844,351 / 1,843,282, compared with 506,618 for C. These counts ignore shifted duplicates. Source locations alone overstate unique information.

More importantly, 62,604 of 82,124 and 62,397 of 82,147 distinct supervised tail examples were present in full somewhere among the broad goal blocks. Narrow had 9,004 and 9,122. Even counting only examples intact inside one block, broad had 27,667 and 27,489 versus 6,829 and 6,886. This is repetition within training. It could make the broad condition more effective simply because it rehearses later labels. C also contains theorem-level overlap whose magnitude these measurements cannot establish.

Retain these manifests as an audit. Before any E23 fitting, construct a separate pool excluding identical visible supervised goal prompts, and prioritize that comparison. Preserve repeated C unchanged. A disjoint exact prompt cannot rule out related states or equivalent statements. Do not substitute a new training corpus without recording the change.

## Revised pools · 21:54 UTC

The first construction aborted before writing any manifests because it omitted a seed offset in the repeated C arm. Restoring the original offset reproduced that exact schedule. The revised H source removes every row sharing the truncated, encoded goal before SEP with any of the later 102,400 imitation draws. There were 81,646 / 81,682 distinct visible prompts at seeds 29 / 41. Of the original 223,421 action examples, 139,785 / 139,759 survived. This left 40.31M / 40.21M available H stream positions.

The new broad mixture uses **48,973,824 positions** with 23,913 distinct formal blocks and 71,739 packed goal blocks. Keep narrow at 16,324,608 positions, a nested one-third subset of both sources. Keep every repeated C position and the exact supervised tails. Alternate representations can still overlap. Reconstruct H from original row IDs and compare the bytes including END markers and the last label. Both streams reproduced with zero duplicate supervised prompts by direct byte equality. All 31,884 / 95,652 narrow / broad input blocks are distinct. At aligned 32-token spans, narrow has 490,172 / 490,323 unique spans and broad 1,407,053 / 1,407,149. The roughly 2.87-fold increase supports a material increase in training text. It is not an estimate of the number of new mathematical ideas. No competition examples or test statements entered these pools.

## Run decision · 20 December 00:10 UTC

Proceed with the three main 9,600-step treatments at both widths and both seeds after E5, E20 and E21b training, within the cumulative cap. E19 showed repeated-quarter C cost 15 / 20 applicable actions versus full C at identical dense token count and that densely packed H can transfer. The revised disjoint comparison tests whether adding distinct goal states helps at fixed exposure. Retain the E20 C learning rate per width and ordinary AdamW throughout. Monitor stability, changing training exposure, device throughput and projected remaining time. Apply the E17 development protocol and strict declaration-token sensitivity, same fixed and name controls, and matched paired file intervals.

The matched-compute 11M extension is conditional on completing the main matrix with stable trajectories and sufficient budget. It addresses whether extra updates can substitute for the bigger model. Use the exact broad data source and tail. If the main matrix saturates early on the broad corpus, prioritize multistep evaluation over more repeats. Decide before run inspection of the extension. Account for the deployment diagnostic separately under the same cap.

## E23 main · 20 December 06:16 UTC

Use the **revised**, disjoint pools above. The larger pool is three times the size of narrow. Every new fit consumed exactly 104,857,600 dense labels followed by 3,844,121 / 3,848,981 action targets, for 157,286,400 padded positions. Repeated C gives 6.42 nominal passes over the formal stream. Narrow and broad give 6.42 / 2.14 passes over the mixtures. Calibration choices were inherited from E20. Each cell gives seed 29 / seed 41 on the original 512-site panel. [Complete diagnostics and timings](joint.tsv).

| Width and first stage | Dev NLL | Applicable | Changed open | Strict with follow-up | Extra over 74 |
|---|---|---|---|---|---|
| 11M short C | .718 / .717 | 74 / 44 | 56 / 36 | 26 / 12 | 5 / 1 |
| 11M repeated C | .649 / .649 | 95 / 60 | 76 / 49 | 33 / 20 | 7 / 3 |
| 11M narrow | .663 / .665 | 97 / 87 | 83 / 72 | 32 / 26 | 5 / 3 |
| 11M broad | .657 / .661 | 97 / 67 | 81 / 56 | 30 / 16 | 6 / 3 |
| 38M short C | .685 / .681 | 82 / 55 | 67 / 44 | 24 / 18 | 6 / 2 |
| 38M repeated C | .629 / .624 | 108 / 72 | 86 / 57 | 36 / 22 | 6 / 6 |
| 38M narrow | .639 / .641 | 90 / 79 | 74 / 61 | 32 / 27 | 6 / 6 |
| 38M broad | .631 / .628 | 91 / 81 | 67 / 67 | 31 / 25 | 6 / 4 |

**More exposure helped.** Repeating the same C pool at four times the dense labels improved applicability by 21 / 16 at 11M and 26 / 17 at 38M. Strict solves gained 7 / 8 and 12 / 4. This also doubles total padded positions, changes the learning-rate schedule and increases training cost. Strict proof intervals included or touched zero. Extra paired differences beyond automation were +2 / +2 and 0 / +4. Repeated C at 38M averaged 664 s per fit versus 291 s at 11M and yielded twelve versus ten extra proof occurrences over the two seeds. It remains the simpler candidate for a longer exposure baseline.

**More variety at fixed exposure did not establish a proof gain.** At 11M, broad minus narrow changed strict proof counts by −2 / −10. At 38M it changed them by −1 / −2. The seed 41 difference at 11M was the only one with a paired file interval excluding zero [−3.9, −.2] percentage points. Dev action NLL improved in all four cases. Increasing block diversity in this already reused theorem pool can improve prediction without improving sampled proof completions. E19's smaller repeat control was more extreme. Neither result supports a universal reuse threshold.

**Capacity remains uncertain.** Larger minus smaller strict totals were +3 / +2 on repeated C, 0 / +1 on narrow and +1 / +9 on broad. Larger models have lower held-out action NLL throughout, and higher actual compute. Padded throughput was 536–541k positions/s at 11M and 236–237k at 38M with 3.26 and 6.24 GB peak allocation. All twelve fits completed without detected contention. Charge 1.6199 exclusive GPU hours. Evaluation used 31,540.03 CPU seconds before summary and the separate prospective replication.

## Padded compute extension decision

Proceed on the already frozen 11M broad schedule for both seeds after E29b. The decline in 11M broad calibration NLL between step 3,200 and 5,600 (.705 to .646 and .706 to .645) then small reversal by 6,400 argues for checking excess repetition. The late plateau makes the gain uncertain. Final action NLL and applicability improved in the repeated-C comparison, and the [matched restart controls](restarts.md) are complete. The point is to compare additional training at smaller width under the same approximate FLOPs as 38M. Freeze before any look at the longer models. Report aggregate repeated passes, timing, optimizer trajectory, controls and proof coverage. The shared guard had about four exclusive hours remaining after E23 main. E29b is projected at 1.1 hours and the extended comparison at .55 hours.

## Equal padded compute · 08:54 UTC

Both 11M long fits completed. [Extended diagnostics](joint-extended.tsv). Charge .5564 additional GPU hours. Dense exposure rose to 478,314,496 predictions (9.77 nominal passes) followed by the same 3,200 supervised updates as 38M broad. The padded 6ND approximation gives 36.0838 versus 36.0842 PFLOP per fit. The estimate omits quadratic attention. For sequence length 512, the two attention matrix products including backward add about 4.70 / 2.97 PFLOP at 11M / 38M if kernels skip the upper triangle, or 9.39 / 5.94 with full square products. These are estimates from layer count, width and padded sequence length, excluding elementwise and optimizer costs. Loop times were 990 / 984 s for 11M versus 666 / 663 s for 38M. Approximate matching on padded FLOPs used about 49% more GPU time for 11M. This is not an equal-wall-time comparison.

| Panel and fit | Applicable | Changed | Direct | Strict | Extra |
|---|---|---|---|---|---|
| Main 11M long | 95 / 91 | 75 / 77 | 17 / 11 | 34 / 26 | 6 / 3 |
| Main 38M broad | 91 / 81 | 67 / 67 | 19 / 9 | 31 / 25 | 6 / 4 |
| Additional 11M long | 95 / 89 | 79 / 76 | 11 / 8 | 32 / 25 | 1 / 0 |
| Additional 38M broad | 91 / 78 | 78 / 68 | 10 / 7 | 28 / 24 | 0 / 2 |

Across the two seeds and two panels, longer-trained 11M gained 3 / 1 and 4 / 1 strict completions compared with the shorter 38M fit. Every corresponding paired file interval included zero. The extra differences were 0 / −1 and +1 / −2. Relative to ordinary 11M broad it gained 4 / 10 and 3 / 8 strict completions, with no increase in additional coverage. Main panel action NLL fell to .625 / .620 for 11M long versus .631 / .628 for 38M broad. The last dense-stage calibration loss for the long fits rose from a low of .625 / .631 to .681 / .703 before SFT. The subsequent imitation phase reduced action loss again. This reversal is consistent with excessive repetition or a mismatch between dense training and the action readout. The schedule does not establish a unique cause.

The longer 11M schedule recovers predictive quality, with little practical gain over 38M broad despite a larger actual time bill. Use both matched-data and actual device cost in planning. Retain the shorter 11M schedule for inexpensive ranking experiments. Do not infer a monotone capacity effect from raw NLL.
