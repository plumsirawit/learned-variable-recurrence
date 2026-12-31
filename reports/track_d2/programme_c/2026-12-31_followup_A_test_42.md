# Follow-up A · miniF2F Test · search seed 42

31 December 2026 · Step 4 complete · Descriptive results with potential training exposure. The v0.3.2 checkpoints trained on all published pairs. These results cover Test seed 42 only. The director authorized parallel Test runs. The seed 41 report will cover the C3 restart comparison.

Across 12 cells of 244 targets, cold verifications rose from **467/2,928 at 8 expansions to 601 at 16 and 698 at 32**. The gains were 134 in expansions 9–16 and 97 in 17–32. The 50 original false closes stayed unverified. Of 2,411 eligible searches repeated from scratch, 272 closed and 231 passed cold verification. Every cell had zero F1 faults (0%). The fixed Test F2 check covered the first 50 paired searches for D8-42M s1 at search seed 41. All 50 matched. There was no separate F2 sample for search seed 42.

## Architecture means

Each percentage averages two training seeds. Gains and binomial standard errors are in percentage points, using 488 observations per architecture. Differences in rank are descriptive.

| Architecture | 8 (%) | 16 (%) | 32 (%) | SE at 32 | Gain 8 to 32 | Gain SE |
| --- | --- | --- | --- | --- | --- | --- |
| D4-42M | 16.189 | 20.492 | 23.77 | 1.927 | 7.582 | 1.198 |
| D8-42M | 15.984 | 19.877 | 22.541 | 1.892 | 6.557 | 1.121 |
| D8-84M | 13.32 | 18.852 | 21.516 | 1.86 | 8.197 | 1.242 |
| G4-42M | 14.959 | 19.877 | 23.156 | 1.91 | 8.197 | 1.242 |
| R-LN-21M | 18.238 | 24.18 | 27.869 | 2.03 | 9.631 | 1.335 |
| R-LN-42M | 17.008 | 19.877 | 24.18 | 1.938 | 7.172 | 1.168 |

- At 8 expansions, R-LN-21M > R-LN-42M > D4-42M > D8-42M > G4-42M > D8-84M.
- At 16 expansions, R-LN-21M > D4-42M > R-LN-42M = G4-42M = D8-42M > D8-84M.
- At 32 expansions, R-LN-21M > R-LN-42M > D4-42M > G4-42M > D8-42M > D8-84M.

## Cell outcomes

The seed suffix identifies the training seed. The three budget columns give cumulative cold verifications. The 8-expansion column uses the frozen baseline. False closes at 8 stayed in the original outcome. Failures in the last column are new verification failures among re-runs.

| Cell | Re-runs | False closes at 8 | 8 | 16 | 32 | New 9–16 | New 17–32 | Failures |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D4-42M s1 | 202 | 3 | 39 | 47 | 55 | 8 | 8 | 2 |
| D4-42M s2 | 200 | 4 | 40 | 53 | 61 | 13 | 8 | 6 |
| D8-42M s1 | 206 | 2 | 36 | 51 | 59 | 15 | 8 | 4 |
| D8-42M s2 | 198 | 4 | 42 | 46 | 51 | 4 | 5 | 3 |
| D8-84M s1 | 210 | 2 | 32 | 42 | 50 | 10 | 8 | 4 |
| D8-84M s2 | 203 | 8 | 33 | 50 | 55 | 17 | 5 | 4 |
| G4-42M s1 | 202 | 3 | 39 | 47 | 53 | 8 | 6 | 4 |
| G4-42M s2 | 207 | 3 | 34 | 50 | 60 | 16 | 10 | 6 |
| R-LN-21M s1 | 197 | 2 | 45 | 55 | 68 | 10 | 13 | 1 |
| R-LN-21M s2 | 196 | 4 | 44 | 63 | 68 | 19 | 5 | 2 |
| R-LN-42M s1 | 198 | 9 | 37 | 45 | 58 | 8 | 13 | 3 |
| R-LN-42M s2 | 192 | 6 | 46 | 52 | 60 | 6 | 8 | 2 |

## Re-run diagnostics and cost

The harness recorded 570,333 Lean calls, 236 tactic timeouts, 236 restart attempts and 18 errors. Every error coincided with a replay mismatch. The result records do not provide a separate unknown-proof-state count. No completed search reached the 1,800-second clock limit. Cell costs allocate the measured totals in proportion to row wall time.

| Cell | Timeouts | Restarts | Errors | Lean calls | Row wall (s) | CPU-h est. | Card-h est. |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D4-42M s1 | 14 | 14 | 1 | 49782 | 31961.89 | 8.879 | 4.536 |
| D4-42M s2 | 21 | 21 | 0 | 45794 | 30890.86 | 8.581 | 4.384 |
| D8-42M s1 | 13 | 13 | 1 | 46987 | 25249.83 | 7.014 | 3.583 |
| D8-42M s2 | 22 | 22 | 3 | 46857 | 22482.78 | 6.246 | 3.191 |
| D8-84M s1 | 16 | 16 | 1 | 50768 | 37043.36 | 10.291 | 5.257 |
| D8-84M s2 | 12 | 12 | 2 | 46213 | 35426.1 | 9.841 | 5.027 |
| G4-42M s1 | 20 | 20 | 2 | 48525 | 15088.29 | 4.192 | 2.141 |
| G4-42M s2 | 21 | 21 | 2 | 48698 | 16016.22 | 4.449 | 2.273 |
| R-LN-21M s1 | 30 | 30 | 2 | 46972 | 24787.85 | 6.886 | 3.518 |
| R-LN-21M s2 | 18 | 18 | 0 | 45067 | 22717.95 | 6.311 | 3.224 |
| R-LN-42M s1 | 24 | 24 | 4 | 47417 | 24533.21 | 6.815 | 3.482 |
| R-LN-42M s2 | 25 | 25 | 0 | 47253 | 27388.51 | 7.609 | 3.887 |

Step 4 used 87.11 charged CPU-hours. The union of worker intervals per card gives an estimated 44.50 card-hours across cards 0, 1 and 2 for this step. Intervals overlap with Test 41, so adding the two steps’ card-hours would double-count shared time. Elapsed time from the first worker start through final settlement was 15.69 hours.

## Paired contrasts

Each pair reports left-only and right-only counts at the same training seed. Differences and paired standard errors use the 244 matched targets and are in percentage points. Within one paired SE the result is labelled no separation. Larger differences are descriptive and do not establish significance.

| Contrast | Left | Right |
| --- | --- | --- |
| H1 | R-LN-21M | D8-42M |
| H2 | R-LN-42M | D8-84M |
| H3 | R-LN-42M | D4-42M |
| H4 | G4-42M | D4-42M |
| H5 | D8-42M | D4-42M |

| Pair | Training seed | Budget | Verified | Search | Verified difference | Paired SE | Reading |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | 1 | 8 | 20 / 11 | 19 / 10 | 3.689 | 2.27 | left higher |
| H1 | 2 | 8 | 17 / 15 | 18 / 16 | 0.82 | 2.318 | no separation |
| H1 | 1 | 16 | 19 / 15 | 15 / 15 | 1.639 | 2.387 | no separation |
| H1 | 2 | 16 | 27 / 10 | 26 / 8 | 6.967 | 2.453 | left higher |
| H1 | 1 | 32 | 20 / 11 | 16 / 10 | 3.689 | 2.27 | left higher |
| H1 | 2 | 32 | 25 / 8 | 22 / 6 | 6.967 | 2.312 | left higher |
| H2 | 1 | 8 | 19 / 14 | 22 / 10 | 2.049 | 2.351 | no separation |
| H2 | 2 | 8 | 21 / 8 | 18 / 7 | 5.328 | 2.181 | left higher |
| H2 | 1 | 16 | 22 / 19 | 24 / 14 | 1.23 | 2.623 | no separation |
| H2 | 2 | 16 | 17 / 15 | 13 / 16 | 0.82 | 2.318 | no separation |
| H2 | 1 | 32 | 21 / 13 | 22 / 8 | 3.279 | 2.38 | left higher |
| H2 | 2 | 32 | 20 / 15 | 17 / 16 | 2.049 | 2.421 | no separation |
| H3 | 1 | 8 | 14 / 16 | 13 / 9 | -0.82 | 2.244 | no separation |
| H3 | 2 | 8 | 20 / 14 | 19 / 11 | 2.459 | 2.385 | left higher |
| H3 | 1 | 16 | 14 / 16 | 13 / 8 | -0.82 | 2.244 | no separation |
| H3 | 2 | 16 | 17 / 18 | 16 / 17 | -0.41 | 2.424 | no separation |
| H3 | 1 | 32 | 16 / 13 | 15 / 5 | 1.23 | 2.206 | no separation |
| H3 | 2 | 32 | 15 / 16 | 12 / 15 | -0.41 | 2.282 | no separation |
| H4 | 1 | 8 | 15 / 15 | 15 / 15 | 0.0 | 2.245 | no separation |
| H4 | 2 | 8 | 13 / 19 | 10 / 17 | -2.459 | 2.313 | right higher |
| H4 | 1 | 16 | 15 / 15 | 16 / 14 | 0.0 | 2.245 | no separation |
| H4 | 2 | 16 | 13 / 16 | 9 / 13 | -1.23 | 2.206 | no separation |
| H4 | 1 | 32 | 12 / 14 | 10 / 10 | -0.82 | 2.089 | no separation |
| H4 | 2 | 32 | 15 / 16 | 11 / 13 | -0.41 | 2.282 | no separation |
| H5 | 1 | 8 | 14 / 17 | 12 / 16 | -1.23 | 2.281 | no separation |
| H5 | 2 | 8 | 20 / 18 | 17 / 15 | 0.82 | 2.526 | no separation |
| H5 | 1 | 16 | 20 / 16 | 20 / 13 | 1.639 | 2.457 | no separation |
| H5 | 2 | 16 | 16 / 23 | 13 / 22 | -2.869 | 2.553 | right higher |
| H5 | 1 | 32 | 23 / 19 | 20 / 15 | 1.639 | 2.654 | no separation |
| H5 | 2 | 32 | 15 / 25 | 10 / 23 | -4.098 | 2.579 | right higher |
