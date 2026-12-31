# Follow-up A · miniF2F Valid · search seed 42

30 December 2026 · Step 2 complete · Descriptive results with potential training exposure. The v0.3.2 checkpoints trained on all published pairs. No Test results enter this report.

Across 12 cells of 244 targets, cold verifications rose from **510/2,928 at 8 expansions to 637 at 16 and 750 at 32**. The gains were 127 in expansions 9–16 and 113 in 17–32. The 39 original false closes stayed unverified. Of 2,379 eligible searches repeated from scratch, 272 closed and 240 passed cold verification. Every cell had zero F1 faults.

## Architecture means

Each percentage averages two training seeds. Gains and binomial standard errors are in percentage points, using 488 observations per architecture. Differences in rank are descriptive.

| Architecture | 8 (%) | 16 (%) | 32 (%) | SE at 32 | Gain 8 to 32 | Gain SE |
| --- | --- | --- | --- | --- | --- | --- |
| D4-42M | 16.598 | 20.902 | 25.82 | 1.981 | 9.221 | 1.31 |
| D8-42M | 17.623 | 21.516 | 25.0 | 1.96 | 7.377 | 1.183 |
| D8-84M | 17.008 | 20.902 | 23.975 | 1.933 | 6.967 | 1.152 |
| G4-42M | 17.008 | 20.082 | 23.156 | 1.91 | 6.148 | 1.087 |
| R-LN-21M | 19.057 | 24.385 | 29.098 | 2.056 | 10.041 | 1.361 |
| R-LN-42M | 17.213 | 22.746 | 26.639 | 2.001 | 9.426 | 1.323 |

- At 8 expansions, R-LN-21M > D8-42M > R-LN-42M > G4-42M = D8-84M > D4-42M.
- At 16 expansions, R-LN-21M > R-LN-42M > D8-42M > D8-84M = D4-42M > G4-42M.
- At 32 expansions, R-LN-21M > R-LN-42M > D4-42M > D8-42M > D8-84M > G4-42M.

## Cell outcomes

The seed suffix identifies the training seed. The three budget columns give cold verifications. False closes at 8 stayed in the original outcome. Failures in the last column are new verification failures among re-runs.

| Cell | Re-runs | False closes at 8 | 8 | 16 | 32 | New 9–16 | New 17–32 | Failures |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D4-42M s1 | 203 | 2 | 39 | 49 | 61 | 10 | 12 | 3 |
| D4-42M s2 | 200 | 2 | 42 | 53 | 65 | 11 | 12 | 3 |
| D8-42M s1 | 201 | 1 | 42 | 52 | 62 | 10 | 10 | 2 |
| D8-42M s2 | 195 | 5 | 44 | 53 | 60 | 9 | 7 | 1 |
| D8-84M s1 | 201 | 2 | 41 | 53 | 60 | 12 | 7 | 2 |
| D8-84M s2 | 197 | 5 | 42 | 49 | 57 | 7 | 8 | 3 |
| G4-42M s1 | 199 | 6 | 39 | 46 | 55 | 7 | 9 | 6 |
| G4-42M s2 | 194 | 6 | 44 | 52 | 58 | 8 | 6 | 2 |
| R-LN-21M s1 | 190 | 1 | 53 | 61 | 71 | 8 | 10 | 1 |
| R-LN-21M s2 | 204 | 0 | 40 | 58 | 71 | 18 | 13 | 4 |
| R-LN-42M s1 | 192 | 2 | 50 | 62 | 70 | 12 | 8 | 1 |
| R-LN-42M s2 | 203 | 7 | 34 | 49 | 60 | 15 | 11 | 4 |

## Re-run diagnostics and cost

The harness recorded 558,161 Lean calls, 256 tactic timeouts, 256 restart attempts and 8 errors. No completed search reached 1,800 seconds. Cell costs allocate the measured totals in proportion to row wall time.

| Cell | Timeouts | Restarts | Errors | Lean calls | Row wall (s) | CPU-h est. | Card-h est. |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D4-42M s1 | 17 | 17 | 1 | 48967 | 25254.14 | 7.015 | 1.984 |
| D4-42M s2 | 22 | 22 | 0 | 46178 | 24573.77 | 6.826 | 1.931 |
| D8-42M s1 | 19 | 19 | 0 | 47068 | 19439.96 | 5.4 | 1.528 |
| D8-42M s2 | 23 | 23 | 0 | 45025 | 16699.07 | 4.639 | 1.312 |
| D8-84M s1 | 25 | 25 | 1 | 46818 | 39343.99 | 10.93 | 3.092 |
| D8-84M s2 | 17 | 17 | 0 | 45921 | 27394.64 | 7.61 | 2.153 |
| G4-42M s1 | 23 | 23 | 2 | 46747 | 40243.25 | 11.179 | 3.162 |
| G4-42M s2 | 18 | 18 | 1 | 47192 | 30046.6 | 8.347 | 2.361 |
| R-LN-21M s1 | 19 | 19 | 1 | 44926 | 22269.29 | 6.186 | 1.75 |
| R-LN-21M s2 | 27 | 27 | 1 | 46645 | 20729.13 | 5.758 | 1.629 |
| R-LN-42M s1 | 20 | 20 | 1 | 45424 | 22269.21 | 6.186 | 1.75 |
| R-LN-42M s2 | 26 | 26 | 0 | 47250 | 24785.29 | 6.885 | 1.948 |

Step 2 used 86.96 charged CPU-hours. The union of worker intervals per card gives an estimated 24.60 card-hours across cards 0 and 2. Elapsed time from the first worker start through final settlement was 13.01 hours.

## Paired contrasts

Each pair reports left-only / right-only counts at the same training seed. Differences and paired standard errors use the 244 matched targets and are in percentage points. Within one paired SE the result is labelled no separation. Larger differences are descriptive and do not establish significance.

| Contrast | Left | Right |
| --- | --- | --- |
| H1 | R-LN-21M | D8-42M |
| H2 | R-LN-42M | D8-84M |
| H3 | R-LN-42M | D4-42M |
| H4 | G4-42M | D4-42M |
| H5 | D8-42M | D4-42M |

| Pair | Training seed | Budget | Verified | Search | Verified difference | Paired SE | Reading |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | 1 | 8 | 24 / 13 | 23 / 12 | 4.508 | 2.476 | left higher |
| H1 | 2 | 8 | 12 / 16 | 8 / 17 | -1.639 | 2.166 | no separation |
| H1 | 1 | 16 | 21 / 12 | 21 / 12 | 3.689 | 2.342 | left higher |
| H1 | 2 | 16 | 19 / 14 | 17 / 15 | 2.049 | 2.351 | no separation |
| H1 | 1 | 32 | 18 / 9 | 18 / 10 | 3.689 | 2.116 | left higher |
| H1 | 2 | 32 | 19 / 8 | 18 / 9 | 4.508 | 2.11 | left higher |
| H2 | 1 | 8 | 19 / 10 | 18 / 9 | 3.689 | 2.194 | left higher |
| H2 | 2 | 8 | 13 / 21 | 11 / 17 | -3.279 | 2.38 | right higher |
| H2 | 1 | 16 | 21 / 12 | 21 / 11 | 3.689 | 2.342 | left higher |
| H2 | 2 | 16 | 20 / 20 | 19 / 15 | 0.0 | 2.592 | no separation |
| H2 | 1 | 32 | 24 / 14 | 22 / 13 | 4.098 | 2.513 | left higher |
| H2 | 2 | 32 | 20 / 17 | 17 / 11 | 1.23 | 2.492 | no separation |
| H3 | 1 | 8 | 20 / 9 | 18 / 7 | 4.508 | 2.188 | left higher |
| H3 | 2 | 8 | 14 / 22 | 13 / 16 | -3.279 | 2.45 | right higher |
| H3 | 1 | 16 | 25 / 12 | 22 / 9 | 5.328 | 2.469 | left higher |
| H3 | 2 | 16 | 18 / 22 | 19 / 16 | -1.639 | 2.59 | no separation |
| H3 | 1 | 32 | 24 / 15 | 20 / 13 | 3.689 | 2.549 | left higher |
| H3 | 2 | 32 | 15 / 20 | 16 / 15 | -2.049 | 2.421 | no separation |
| H4 | 1 | 8 | 13 / 13 | 14 / 10 | 0.0 | 2.09 | no separation |
| H4 | 2 | 8 | 16 / 14 | 16 / 10 | 0.82 | 2.244 | no separation |
| H4 | 1 | 16 | 15 / 18 | 15 / 13 | -1.23 | 2.353 | no separation |
| H4 | 2 | 16 | 15 / 16 | 15 / 13 | -0.41 | 2.282 | no separation |
| H4 | 1 | 32 | 16 / 22 | 16 / 15 | -2.459 | 2.521 | no separation |
| H4 | 2 | 32 | 13 / 20 | 15 / 19 | -2.869 | 2.347 | right higher |
| H5 | 1 | 8 | 14 / 11 | 13 / 11 | 1.23 | 2.048 | no separation |
| H5 | 2 | 8 | 16 / 14 | 15 / 10 | 0.82 | 2.244 | no separation |
| H5 | 1 | 16 | 18 / 15 | 16 / 14 | 1.23 | 2.353 | no separation |
| H5 | 2 | 16 | 15 / 15 | 14 / 12 | 0.0 | 2.245 | no separation |
| H5 | 1 | 32 | 20 / 19 | 16 / 17 | 0.41 | 2.559 | no separation |
| H5 | 2 | 32 | 14 / 19 | 13 / 17 | -2.049 | 2.351 | no separation |
