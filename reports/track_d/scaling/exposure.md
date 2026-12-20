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
