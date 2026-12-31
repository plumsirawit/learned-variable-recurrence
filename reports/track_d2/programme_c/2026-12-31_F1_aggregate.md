# F1 · Goal loss at 5M · Zahedi

31 December 2026 · Revisions 3 and 4 · Development results only. All ten runs completed 30,000 steps at batch size 64 with bf16 on L40S. Revision 3 completed six R-LN-inj runs and their depth sweeps. The approved revision 4 invocation completed the four D4 runs after the revision 3 CPU stop. G-all had higher tactic-only development NLL than B on both seeds for both architectures.

## R-LN-inj endpoints

The primary measure is tactic-only development negative log likelihood (NLL) per character at depth 3 from the separate depth sweep. Differences subtract B at the same seed. Lower NLL is better. Exact match uses the trainer’s sample of up to 100 development goals. Supervised positions are counts from the last training batch. The trainer did not record all-step averages, token throughput or separate goal-only development NLL.

| Arm | Seed | NLL at 3 | Difference vs B | Exact match | Tactic positions | Goal positions | Train seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B | 1 | 0.588158 | +0.000000 | 5% | 2885 | 0 | 8308 |
| B | 2 | 0.589243 | +0.000000 | 4% | 3262 | 0 | 8347 |
| G-all | 1 | 0.673639 | +0.085481 | 3% | 2885 | 24543 | 7288 |
| G-all | 2 | 0.666169 | +0.076926 | 4% | 3262 | 21042 | 7312 |
| G-sum | 1 | 0.587302 | -0.000856 | 4% | 2885 | 24543 | 7400 |
| G-sum | 2 | 0.58839 | -0.000853 | 6% | 3262 | 21042 | 7421 |

## Trainer evaluation curve

The trainer recorded tactic-only development NLL per character every 5,000 steps. All 36 evaluations were finite, with zero skipped steps.

| Arm | Seed | 5k | 10k | 15k | 20k | 25k | 30k |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B | 1 | 0.7831 | 0.6934 | 0.6405 | 0.6107 | 0.5923 | 0.5882 |
| B | 2 | 0.7767 | 0.6835 | 0.6402 | 0.6105 | 0.5919 | 0.5893 |
| G-all | 1 | 0.7991 | 0.7338 | 0.7050 | 0.6875 | 0.6742 | 0.6737 |
| G-all | 2 | 0.7955 | 0.7356 | 0.6991 | 0.6817 | 0.6704 | 0.6661 |
| G-sum | 1 | 0.7200 | 0.6535 | 0.6174 | 0.6007 | 0.5862 | 0.5873 |
| G-sum | 2 | 0.7263 | 0.6503 | 0.6175 | 0.6000 | 0.5901 | 0.5883 |

## Depth sweep

Each column reports development NLL at the indicated recurrence depth. Depths 12 and 16 are additional measurements from the pinned sweep.

| Arm | Seed | 1 | 2 | 3 | 4 | 6 | 8 | 12 | 16 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B | 1 | 0.628049 | 0.591851 | 0.588158 | 0.589359 | 0.591745 | 0.592829 | 0.593316 | 0.593393 |
| B | 2 | 0.624677 | 0.592536 | 0.589243 | 0.590725 | 0.593443 | 0.594407 | 0.594742 | 0.594826 |
| G-all | 1 | 0.725764 | 0.679554 | 0.673639 | 0.675482 | 0.682128 | 0.686766 | 0.690525 | 0.691644 |
| G-all | 2 | 0.714591 | 0.671772 | 0.666169 | 0.667089 | 0.671184 | 0.673657 | 0.675036 | 0.67531 |
| G-sum | 1 | 0.630822 | 0.591053 | 0.587302 | 0.588593 | 0.592046 | 0.593729 | 0.594587 | 0.594696 |
| G-sum | 2 | 0.627957 | 0.591824 | 0.58839 | 0.589947 | 0.5934 | 0.595013 | 0.595848 | 0.596028 |

## D4 · Revision 4 endpoints and curves

The D4 comparison uses the trainer's 30,000-step evaluation. All 24 evaluations were finite with zero skipped steps. Differences use the displayed four-decimal NLLs. The two B runs also provide F3's AdamW cosine baselines.

| Arm | Seed | NLL at 30k | Difference vs B | Exact match | Tactic positions | Goal positions | Train seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B | 1 | 0.6207 | +0.0000 | 5% | 2885 | 0 | 3845 |
| B | 2 | 0.6162 | +0.0000 | 5% | 3262 | 0 | 3844 |
| G-all | 1 | 0.6962 | +0.0755 | 3% | 2885 | 24543 | 3803 |
| G-all | 2 | 0.6953 | +0.0791 | 4% | 3262 | 21042 | 3805 |

| Arm | Seed | 5k | 10k | 15k | 20k | 25k | 30k |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B | 1 | 0.7849 | 0.7089 | 0.6662 | 0.6401 | 0.6242 | 0.6207 |
| B | 2 | 0.7870 | 0.7029 | 0.6581 | 0.6325 | 0.6202 | 0.6162 |
| G-all | 1 | 0.8073 | 0.7534 | 0.7262 | 0.7077 | 0.6973 | 0.6962 |
| G-all | 2 | 0.8108 | 0.7552 | 0.7287 | 0.7124 | 0.7008 | 0.6953 |

## D4 · Revision 3 interrupted attempts

The F1 CPU limit stopped the original attempts at 14:48 CET. The last logged steps below document partial progress only. The revision 4 results above exclude these evaluations.

| Arm | Seed | Last logged step |
| --- | --- | --- |
| B | 1 | 5000 |
| B | 2 | 20000 |
| G-all | 1 | 20000 |
| G-all | 2 | 5000 |

## Cost

F1 used 19.21 of 21 core-hours and 10.34 of 12 card-hours across both invocations, including interrupted work and sweeps. Revision 3 accounted for 14.95 core-hours and 8.21 card-hours. The monitor counted one core per active slot and the union of occupied intervals on each card. Individual training times overlap.
