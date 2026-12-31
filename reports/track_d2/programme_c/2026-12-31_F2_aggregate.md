# F2 · Rename and shuffle at 5M · Zahedi

31 December 2026 · Training and development measurements only

Both revision 4 A1 runs completed 30,000 steps at batch size 64 on L40S with bf16. Both checkpoints and depth sweeps are present. Dante reported relaying both checkpoints with checksums around 19:21 CET. Receiver verification and the verified search outcome are outside this training report.

## Original development data

A0 reuses the matched [F1 B](2026-12-31_F1_aggregate.md) runs. Differences subtract A0 from A1 at the same seed. Lower tactic-only NLL per character is better. The trainer endpoints are rounded to four places, and the depth-3 sweep is shown separately. Neither seed crossed the 0.01 NLL harm threshold. The search criterion remains necessary for a decision.

| Seed | A0 trainer | A1 trainer | A0 depth 3 | A1 depth 3 | Difference | A1 exact match | Fallbacks | Train seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.5882 | 0.5924 | 0.588158 | 0.592377 | +0.004219 | 5% | 3065 | 8501 |
| 2 | 0.5893 | 0.5880 | 0.589243 | 0.588073 | -0.001171 | 3% | 3245 | 8493 |

## A1 training curves

All twelve trainer evaluations were finite with zero skipped steps. The 6,310 fallbacks count overlength augmentations reverted across both runs. Counts use the final cumulative value per run.

| Seed | 5k | 10k | 15k | 20k | 25k | 30k | Final tactic positions | Final goal positions |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.8074 | 0.7081 | 0.6528 | 0.6246 | 0.5989 | 0.5924 | 2977 | 0 |
| 2 | 0.7886 | 0.6926 | 0.6435 | 0.613 | 0.5957 | 0.588 | 3347 | 0 |

## A1 depth sweeps

| Seed | 1 | 2 | 3 | 4 | 6 | 8 | 12 | 16 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.629752 | 0.596585 | 0.592377 | 0.593189 | 0.595529 | 0.596407 | 0.596799 | 0.596858 |
| 2 | 0.627084 | 0.591152 | 0.588073 | 0.589351 | 0.592131 | 0.593249 | 0.593686 | 0.593798 |

## Accounting

Both revision 3 attempts stopped without a checkpoint. Including those attempts and both revision 4 sweeps, local usage was 4.81 of 15 training core-hours and 2.42 of 6 training card-hours. The overall F2 ceilings are 40 core-hours and 10 card-hours with 25 core-hours reserved for search. No search ran on Zahedi under F2.
