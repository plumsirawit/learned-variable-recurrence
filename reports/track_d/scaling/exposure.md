# E53 · Joint scaling at the prospective dense and supervised budgets

## Design before any fit

Can extra text variety help 38M more than 11M at the longer budget considered for a subsequent pilot? Compare two nested pools with the same component weights, training time in updates, all supervised rows and their order. Run the same conventional AdamW, clipping and cosine resets with the E20 width-specific peaks. Use independent random initialization for every fit with paired seeds 29 and 41. Forward shapes, attention, target counts and schedule are fixed across widths. Estimated 6ND is larger at 38M. Compare costs directly, and do not interpret a positive width effect as an equal-compute win.

Each of 15,259 dense steps uses 10 E23 Mathlib source blocks, 4 packed human state blocks after excluding all later visible action prompts, 1 E31 definition and documentation block, 5 E29 kernel blocks and 12 screened E50 obligation blocks. Total 250,003,456 causal predictions. No competition data. The first 12,000 E31b supervised steps follow, with the exact earlier draws. Treat all alternative renderings as text pretraining only. E50 contributes states that were screened against the entire original human prompt list. Exact block deduplication cannot eliminate repeated mathematical content, and earlier proofs can contain human action substrings.

Use every available distinct block up to the exposure count for each component in the broad condition. The compact condition uses the first quarter of those source-specific shuffled pools rounded down, with replacement only after completing a cycle. Pair the order of their first encounter with the corresponding broad stream. Use separate deterministic order generators for the five components. Keep the same blocked content in the calibration set across fits. Document source repetition separately. This tests variety of available training text including the range of parent theorems. It cannot isolate unique mathematical concepts. A third formal source and human-only control is optional after evaluating the shorter E51 substitution and cost.

Primary contrast is 38M broad versus 38M compact on verified completions, with the same comparison at 11M and the paired difference of differences. Secondary contrasts cover width under each supply and incremental proof yield over the symbolic controls. Use the existing main and additional 512 sites, no new development roots. Measure activation drift, gradient norms, clipping, held-out human NLL, identifier correctness, audited open states and strict completions. Compare multistep utility separately before any scaling recommendation. Report failures and both seeds, including file-based intervals. This is exploratory after prior work on these panels.

Preflight only until source eligibility, schedules and both E51 training stability and the remaining resource budget are checked. Roughly 3–4 exclusive GPU-hours expected for eight fits, with CPU evaluation concurrent. No change in authorization.

## Audited schedules · 18:05 UTC

| Component | Compact blocks 29 / 41 | Broad blocks 29 / 41 | Broad passes |
|---|---:|---:|---:|
| Formal source | 7,971 | 31,884 | 4.786 |
| Packed human states | 5,512 / 5,508 | 22,050 / 22,033 | 2.768 / 2.770 |
| Definitions and documentation | 1,571 | 6,285 | 2.428 |
| Whole kernel proofs | 19,073 | 76,295 | 1 |
| Obligation text | 45,777 | 183,108 | 1 |

Compact contains 40,910,848 / 40,908,800 distinct positions and broad 163,646,464 / 163,637,760. The latter amounts to 1.53 average passes, but whole proof and subterm blocks are visited once and source appears almost five times. Compact repeats roughly four times as often as broad in every component. This explicitly tests data reuse including substantial oversampling of the compact formal stream. There are 181,159 / 181,256 visible supervised prompts with 14,391,339 / 14,418,917 supervised labels.

Reproduce via `THREADS=2 CORES=39-40 bash track_d/cpu.sh track_d.exposure_plan` and `track_d.long_audit` with the same wrapper. The audit rebuilt the packed human stream from unpadded sequences, rejected visible prompt reuse, compared original supervision and calibration with the existing bundles, reconstructed block boundaries and confirmed nested membership and no within-cycle replacement. Both private bundle hashes are pinned.

A filename collision during preparation briefly replaced the old exposure audit module and raw log. The old module was restored from the branch and the log was restored byte for byte from the 20 December local filesystem snapshot. All 14 old measurement files and both panels passed their original hashes, and the original timing record of 10,156.41 CPU seconds and 3,304.54 wall seconds matched. The new verifier and log now have separate names. Use no-clobber redirection for new logs.

### Bounded execution

Run `bash track_d/long_series.sh fit` and `bash track_d/long_series.sh eval` separately. The fit chain waits until E51 has all four receipts. It requires uncontended completion, declining action objective over each supervised tail, activation and gradient finiteness enforced by the training loop and observed peak allocation below 20 GiB. It stops for review on failure. E53 has a five-hour sublimit inclusive of its own unsuccessful requests and an additional 120-second allowance check per ticket. The global 28-hour guard and the December 22 deadline apply separately. Interruptible turns use 1,350 / 2,700 internal seconds at 11M / 38M and atomic saves every 400 updates and at phase boundaries. Preserve all costs and both outcomes.

Use compact then broad at seed 29 and the reverse at 41, alternating width order. When the E49 likelihood result is available and a local type-release marker is present, the same queue can insert its four bounded generation tickets after a complete pair. E49 generation has separate ledger entries within the medium cap. No co-scheduling of GPU workloads. CPU evaluations wait for the matching training receipts, including the additional-panel replay after both widths. The E53 results can be regenerated with `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.long_report`.

## Final E53 results · both seeds

[Exact aggregates](../evidence/E53.json) include paired effects for each panel, the width-by-diversity interaction, calibration and held-out losses, clipping, gradients, activations and relative steps. Each fit processed 446,611,456 padded positions. The main panel has 20,658 loss targets and 470 identifier-bearing references. Parsed is the main-panel raw parser count. Exact IDs is the main-panel exact identifier metric. Applicable and changed are audited totals across both panels. New counts strict completions outside the 149-site control union. Main and additional each contain 512 roots. Additional uses its own screened combined verdict. A closure may include the fixed postlude.

| Seed | Model and pool | Holdout NLL | Parsed | Exact IDs | Applicable | Changed | Main | Additional | New |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 29 | 11M compact | .61178 | 486 | 9 | 207 | 163 | 39 | 31 | 8 |
| 29 | 11M broad | .60438 | 486 | 10 | 234 | 194 | 40 | 32 | 11 |
| 29 | 38M compact | .61738 | 500 | 8 | 216 | 184 | 33 | 35 | 6 |
| 29 | 38M broad | .60241 | 502 | 9 | 177 | 151 | 26 | 31 | 9 |
| 41 | 11M compact | .60256 | 481 | 9 | 168 | 140 | 24 | 26 | 2 |
| 41 | 11M broad | .60511 | 495 | 7 | 181 | 138 | 30 | 29 | 7 |
| 41 | 38M compact | .61510 | 499 | 8 | 168 | 135 | 31 | 24 | 5 |
| 41 | 38M broad | .59448 | 489 | 12 | 189 | 159 | 32 | 32 | 11 |

The primary 38M broad minus compact contrast was −7 and −4 sites at seed 29 (main and additional file intervals −3.89 to +0.82 and −2.64 to +1.08 percentage points). At seed 41 it was +1 and +8 (−1.37 to +1.81 and 0.00 to +3.23). The preregistered interaction was −8 and −5 at seed 29, then −5 and +5 at seed 41. All four interaction intervals cross zero. Wider broad won on holdout NLL in both seeds but the strict total versus 11M broad changed by −15 and +5. Broad added 3 / 5 and 3 / 6 completions outside the basic controls at 11M and 38M respectively, a secondary pattern on the same roots. Do not count the two seeds as independent problem samples.

The 11M fits processed 538,501–546,143 positions/s, peaking at 3.62 GiB allocated. At 38M this was 236,591–237,208 and 6.40 GiB. Aggregate exclusive training was 3.0519 hours. Larger width clipped 23.02–26.42% of supervised updates versus 0.96–3.78% at 11M despite the lower peak. Lower terminal training loss and higher clipping motivate the [transfer control](transfer_rate.md). They do not distinguish memorization, gradient scaling and action mismatch on their own. The matched exposure experiment changes training cost. [Feedback readout](deferred.md) uses the same checkpoints.
