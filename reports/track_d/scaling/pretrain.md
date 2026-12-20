# D1-E20 · Paired replication with width-specific AdamW selection

Frozen before the extra fits. E17 suggested a large pretraining benefit at the smaller size. E14 showed signs could reverse across learning rates. Keep the [E17 recipe](../training/recipes.md), its calibration set, constant padded shape, full formal LM stage C or tactic stage T, and shared imitation tail. Use three seeds for each of the four selected configurations.

## Selection and accounting

1. Tune peak learning rate on seed 17 at .0003, .0006 and .001 separately for T and C at **each** width. One peak applies to both stages. Minimize final calibration NLL over 362 actions. Break exact ties toward the lower rate. Keep the same optimizer reset, initialization, clipping, batch and draws. Reuse all four .001 checkpoints. Retain all trials. The grid covers a factor of 3.33 and cannot locate optima beyond its edges.
2. Freeze all four choices before inspecting proof outcomes of any new rate trials. Evaluate the selected fits on the existing panel. Use seeds 29 and 41 as confirmation with each seed getting a new, paired stream for both widths. Reuse E19 seed 29 T and C at 11M if selected, and fit the 38M .001 reference at seed 29 even when another rate is selected. This permits one further fixed-rate comparison. The seed-17 development results prompted the design. Use confirmation seeds to assess repeatability.
3. For every selected model record calibration, dev action NLL, exact action and identifier precision and recall, parsing, independent Lean applicability and changed open state, direct closures and completions with the fixed finisher. Count incremental proofs over the symbolic union and compare proof sets by site, with paired file-cluster intervals within seeds. The 512 sites remain development evidence. Summarize per seed, avoiding any assumption that repeated evaluation creates more independent theorems.
4. Compare C minus T within width and 38M minus 11M within recipe. Also report the difference between the two C minus T effects. A larger gain at 38M with more targets does not establish a capacity effect at matched compute. Report padded 6ND, targets, paid GPU wall time, verification cost separately, and address data and compute jointly in a subsequent experiment. No speed comparison during contention.

Approximately 1,900 seconds for tuning plus up to 2,600 seconds for confirmation and references using E17 timings. Reuse completed checkpoints without double charging. Keep the exact E17 baseline data identity when reusing a run. All added tickets count towards the amended cumulative 12-hour budget. Limit each to 30 minutes, check the current remaining time and release between groups. Interruptions resume from a compatible checkpoint. No 100–150M fits.

## Rate selection and exploratory seed 17 · 20 December

| Model | Cal at .0003 | Cal at .0006 | Cal at .001 | Selected | Dev NLL | Applicable | Changed | Direct | Total | Strict | Strict new |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 11M T | .7799 | .7491 | .7527 | .0006 | .7989 | 18 | 13 | 2 | 6 | 6 | 0 |
| 11M C | .6915 | .6786 | .6777 | .001 | .7141 | 65 | 54 | 9 | 17 | 16 | 2 |
| 38M T | .7237 | .7472 | .7545 | .0003 | .7673 | 41 | 29 | 8 | 15 | 14 | 2 |
| 38M C | .6428 | .6492 | .6613 | .0003 | .6771 | 62 | 49 | 11 | 21 | 20 | 1 |

Both 38M arms favored the lowest tested rate. The optimum may lie outside this grid. Calibration differences between the fastest two rates were small at 11M, especially C. Relative to the .001 pretraining reference, the selected 38M model recovered 23 applicable actions and 12 verified sites. Compared with the selected 11M C it led by four strict solves but trailed by three applicable actions, five changed open states and one strict solve outside automation. Seed 17 tuned these rates after E17 originally motivated the comparison. Do not use these numbers alone to recommend more capacity. Tuning consumed .5321 additional exclusive hours. The three new selected evaluations used 7,019.54 CPU seconds including audits. Original 11M C results reused.

## Confirmation · 20 December

Calibration and greedy decisions are frozen as above. Each row uses the same 512 development sites, including 484 associated actions within the loss cap. Changed means a changed open proof state after independent verification. Standalone means the complete output passed without a finisher and without the declaration identifier. Strict adds the fixed follow-up where appropriate. Extra counts strict proofs outside the 74-site control union. The [full table](pretrain.tsv) includes syntax, identifier precision and recall, stage means, clipping and update probes. Self-name exclusions apply to the strict and standalone columns. Earlier direct counts include the historical name policy.

| Seed | Model and recipe | Cal NLL | Dev NLL | Parsed | Applicable | Changed | Standalone | Strict | Extra |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 29 | 11M T | .795 | .842 | 462 | 40 | 27 | 6 | 12 | 0 |
| 29 | 11M C | .678 | .718 | 456 | 74 | 56 | 14 | 26 | 5 |
| 29 | 38M T | .723 | .769 | 466 | 36 | 24 | 8 | 14 | 2 |
| 29 | 38M C | .650 | .685 | 474 | 82 | 67 | 12 | 24 | 6 |
| 29 | 38M T .001 | .763 | .808 | 475 | 37 | 27 | 7 | 14 | 2 |
| 29 | 38M C .001 | .658 | .701 | 464 | 76 | 62 | 11 | 29 | 2 |
| 41 | 11M T | .744 | .793 | 462 | 23 | 18 | 4 | 7 | 1 |
| 41 | 11M C | .682 | .717 | 438 | 44 | 36 | 6 | 12 | 1 |
| 41 | 38M T | .711 | .758 | 421 | 31 | 23 | 6 | 11 | 2 |
| 41 | 38M C | .642 | .681 | 460 | 55 | 44 | 8 | 18 | 2 |

* **Formal pretraining replicated for applicability.** C minus T at 11M gained 34 and 21 sites, with paired file-bootstrap intervals of [3.8, 9.6] and [1.5, 7.1] percentage points. At 38M it gained 46 and 24, intervals [4.9, 13.4] and [1.7, 7.9]. Strict proof gains of 14 and five at 11M, ten and seven at 38M, excluded zero only for seed 29 at each size. These intervals resample files within each seed. Hypothesis multiplicity, seed variation and repeated panel use limit their interpretation.
* **The capacity effect is unresolved.** At 38M versus 11M with C, lower dev NLL replicated. Applicability gained eight (41 gains and 33 losses) and 11 (27 gains and 16 losses). Intervals were [−1.76, 5.00] and [0, 4.43] points. Strict proof differences were −2 and +6 with intervals [−2.4, 1.4] and [−.4, 2.8]. Both seeds added one extra strict proof over the corresponding 11M count outside automation. Across seed runs, the two larger C fits used 659.3 training seconds for eight extra proof occurrences, the two smaller fits 288.4 seconds for six. That is 82 versus 48 training seconds per occurrence. This does not deduplicate across runs and excludes calibration, inference, checks and setup. The same data and update counts imply different compute.
* **Optimization remains material.** At seed 29, 38M C at .001 had worse NLL and five more strict proofs than at .0003, yet four fewer beyond the controls. Its final probe last-layer output RMS was 13.36 versus 1.36, with first QKV relative step .000744 versus .000335. At the selected rate 38M C clipped 71% and 78% of imitation updates versus 14% and 16% at 11M. The seed 29 high-rate 38M C clipped only 2.3% in imitation. Low clipping alone is a poor selection criterion. E21b tests the joint parameterization. No claim that activation scale caused the proof differences.

The seed 29 and 41 training tickets added .6798 exclusive GPU hours, including the separate high-rate control and reusing the selected 11M C at seed 29. E20 added 1.2119 hours in total. New confirmation evaluations cost 13,669.88 and 8,917.68 CPU seconds in 1,266.95 and 838.96 wall seconds. No timeout in the direct or postlude outcomes of the confirmation policies. Continue the [fresh-site check](prospective.md).
