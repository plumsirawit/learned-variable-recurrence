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
