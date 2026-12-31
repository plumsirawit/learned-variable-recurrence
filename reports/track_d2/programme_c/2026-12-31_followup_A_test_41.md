# Follow-up A · miniF2F Test · search seed 41

31 December 2026 · Step 3 complete · Descriptive results with potential training exposure. The v0.3.2 checkpoints trained on all published pairs. These results cover Test seed 41 and the C3 comparison with the two frozen 8-expansion baselines.

Across 12 cells of 244 targets, cold verifications rose from **480/2,928 at 8 expansions to 599 at 16 and 702 at 32**. The gains were 119 in expansions 9–16 and 103 in 17–32. The 47 original false closes stayed unverified. Of 2,401 eligible searches repeated from scratch, 247 closed and 222 passed cold verification. Every cell had zero F1 faults (0%). The fixed Test F2 check covered the first 50 paired searches for D8-42M s1 at search seed 41. All 50 matched.

## Architecture means

Each percentage averages two training seeds. Gains and binomial standard errors are in percentage points, using 488 observations per architecture. Differences in rank are descriptive.

| Architecture | 8 (%) | 16 (%) | 32 (%) | SE at 32 | Gain 8 to 32 | Gain SE |
| --- | --- | --- | --- | --- | --- | --- |
| D4-42M | 14.959 | 18.852 | 22.131 | 1.879 | 7.172 | 1.168 |
| D8-42M | 16.189 | 19.672 | 22.336 | 1.885 | 6.148 | 1.087 |
| D8-84M | 13.73 | 18.648 | 22.336 | 1.885 | 8.607 | 1.27 |
| G4-42M | 16.393 | 19.672 | 23.975 | 1.933 | 7.582 | 1.198 |
| R-LN-21M | 19.262 | 24.795 | 26.844 | 2.006 | 7.582 | 1.198 |
| R-LN-42M | 17.828 | 21.107 | 26.23 | 1.991 | 8.402 | 1.256 |

- At 8 expansions, R-LN-21M > R-LN-42M > G4-42M > D8-42M > D4-42M > D8-84M.
- At 16 expansions, R-LN-21M > R-LN-42M > G4-42M = D8-42M > D4-42M > D8-84M.
- At 32 expansions, R-LN-21M > R-LN-42M > G4-42M > D8-84M = D8-42M > D4-42M.

## Cell outcomes

The seed suffix identifies the training seed. The three budget columns give cumulative cold verifications. The 8-expansion column uses the frozen baseline. False closes at 8 stayed in the original outcome. Failures in the last column are new verification failures among re-runs.

| Cell | Re-runs | False closes at 8 | 8 | 16 | 32 | New 9–16 | New 17–32 | Failures |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D4-42M s1 | 212 | 2 | 30 | 43 | 52 | 13 | 9 | 3 |
| D4-42M s2 | 198 | 3 | 43 | 49 | 56 | 6 | 7 | 2 |
| D8-42M s1 | 202 | 6 | 36 | 48 | 54 | 12 | 6 | 0 |
| D8-42M s2 | 195 | 6 | 43 | 48 | 55 | 5 | 7 | 1 |
| D8-84M s1 | 210 | 2 | 32 | 45 | 54 | 13 | 9 | 2 |
| D8-84M s2 | 202 | 7 | 35 | 46 | 55 | 11 | 9 | 4 |
| G4-42M s1 | 200 | 2 | 42 | 50 | 61 | 8 | 11 | 2 |
| G4-42M s2 | 203 | 3 | 38 | 46 | 56 | 8 | 10 | 2 |
| R-LN-21M s1 | 199 | 1 | 44 | 60 | 67 | 16 | 7 | 3 |
| R-LN-21M s2 | 191 | 3 | 50 | 61 | 64 | 11 | 3 | 1 |
| R-LN-42M s1 | 195 | 4 | 45 | 52 | 68 | 7 | 16 | 1 |
| R-LN-42M s2 | 194 | 8 | 42 | 51 | 60 | 9 | 9 | 4 |

## Re-run diagnostics and cost

The harness recorded 571,355 Lean calls, 237 tactic timeouts, 237 restart attempts and 13 errors. Every error coincided with a replay mismatch. The result records do not provide a separate unknown-proof-state count. No completed search reached the 1,800-second clock limit. Cell costs allocate the measured totals in proportion to row wall time.

| Cell | Timeouts | Restarts | Errors | Lean calls | Row wall (s) | CPU-h est. | Card-h est. |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D4-42M s1 | 18 | 18 | 2 | 51422 | 25411.81 | 7.091 | 2.767 |
| D4-42M s2 | 22 | 22 | 1 | 47017 | 24185.46 | 6.748 | 2.633 |
| D8-42M s1 | 13 | 13 | 1 | 47519 | 31590.39 | 8.814 | 3.439 |
| D8-42M s2 | 25 | 25 | 0 | 45746 | 29067.73 | 8.111 | 3.165 |
| D8-84M s1 | 14 | 14 | 1 | 50178 | 36921.84 | 10.302 | 4.02 |
| D8-84M s2 | 14 | 14 | 1 | 46451 | 36333.57 | 10.138 | 3.956 |
| G4-42M s1 | 22 | 22 | 0 | 47618 | 41423.85 | 11.558 | 4.51 |
| G4-42M s2 | 25 | 25 | 3 | 49554 | 41155.1 | 11.483 | 4.481 |
| R-LN-21M s1 | 34 | 34 | 0 | 46372 | 21640.88 | 6.038 | 2.356 |
| R-LN-21M s2 | 15 | 15 | 0 | 45957 | 18886.6 | 5.27 | 2.056 |
| R-LN-42M s1 | 16 | 16 | 3 | 46749 | 50410.8 | 14.066 | 5.488 |
| R-LN-42M s2 | 19 | 19 | 1 | 46772 | 32553.69 | 9.083 | 3.544 |

Step 3 used 108.70 charged CPU-hours. The union of worker intervals per card gives an estimated 42.41 card-hours across cards 0, 1 and 2 for this step. Intervals overlap with Test 42, so adding the two steps’ card-hours would double-count shared time. Elapsed time from the first worker start through final settlement was 17.60 hours.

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
| H1 | 1 | 8 | 20 / 12 | 15 / 12 | 3.279 | 2.309 | left higher |
| H1 | 2 | 8 | 22 / 15 | 18 / 14 | 2.869 | 2.486 | left higher |
| H1 | 1 | 16 | 24 / 12 | 20 / 11 | 4.918 | 2.439 | left higher |
| H1 | 2 | 16 | 26 / 13 | 23 / 12 | 5.328 | 2.537 | left higher |
| H1 | 1 | 32 | 24 / 11 | 20 / 9 | 5.328 | 2.401 | left higher |
| H1 | 2 | 32 | 24 / 15 | 20 / 14 | 3.689 | 2.549 | left higher |
| H2 | 1 | 8 | 22 / 9 | 23 / 8 | 5.328 | 2.256 | left higher |
| H2 | 2 | 8 | 17 / 10 | 17 / 9 | 2.869 | 2.122 | left higher |
| H2 | 1 | 16 | 18 / 11 | 18 / 10 | 2.869 | 2.199 | left higher |
| H2 | 2 | 16 | 18 / 13 | 16 / 13 | 2.049 | 2.278 | no separation |
| H2 | 1 | 32 | 25 / 11 | 25 / 10 | 5.738 | 2.431 | left higher |
| H2 | 2 | 32 | 16 / 11 | 17 / 11 | 2.049 | 2.126 | no separation |
| H3 | 1 | 8 | 23 / 8 | 22 / 5 | 6.148 | 2.248 | left higher |
| H3 | 2 | 8 | 17 / 18 | 17 / 13 | -0.41 | 2.424 | no separation |
| H3 | 1 | 16 | 22 / 13 | 19 / 10 | 3.689 | 2.413 | left higher |
| H3 | 2 | 16 | 19 / 17 | 19 / 12 | 0.82 | 2.458 | no separation |
| H3 | 1 | 32 | 30 / 14 | 27 / 11 | 6.557 | 2.686 | left higher |
| H3 | 2 | 32 | 20 / 16 | 19 / 8 | 1.639 | 2.457 | no separation |
| H4 | 1 | 8 | 21 / 9 | 21 / 9 | 4.918 | 2.223 | left higher |
| H4 | 2 | 8 | 14 / 19 | 13 / 18 | -2.049 | 2.351 | no separation |
| H4 | 1 | 16 | 23 / 16 | 19 / 14 | 2.869 | 2.553 | left higher |
| H4 | 2 | 16 | 16 / 19 | 15 / 17 | -1.23 | 2.423 | no separation |
| H4 | 1 | 32 | 26 / 17 | 22 / 14 | 3.689 | 2.677 | left higher |
| H4 | 2 | 32 | 15 / 15 | 13 / 13 | 0.0 | 2.245 | no separation |
| H5 | 1 | 8 | 18 / 12 | 18 / 8 | 2.459 | 2.239 | left higher |
| H5 | 2 | 8 | 15 / 15 | 15 / 12 | 0.0 | 2.245 | no separation |
| H5 | 1 | 16 | 22 / 17 | 20 / 13 | 2.049 | 2.556 | no separation |
| H5 | 2 | 16 | 14 / 15 | 14 / 12 | -0.41 | 2.207 | no separation |
| H5 | 1 | 32 | 19 / 17 | 17 / 14 | 0.82 | 2.458 | no separation |
| H5 | 2 | 32 | 14 / 15 | 12 / 11 | -0.41 | 2.207 | no separation |

## C3 · Single run and restart portfolio

The single 16-expansion run verified 599. The union of independent eight-expansion runs at search seeds 41 and 42 verified 610. The single run alone verified 74, and the portfolio alone verified 85. Both use the same expansion budget. The original runs lack Lean-call counts and the extension records only whole-search totals. Calls through expansion 16 and portfolio calls are unavailable, so the 20% call-matching test is indeterminate. No four-seed comparison was made.

| Cell | Single 16 | Portfolio 8 + 8 | Single only | Portfolio only |
| --- | --- | --- | --- | --- |
| D4-42M s1 | 43 | 44 | 9 | 10 |
| D4-42M s2 | 49 | 54 | 1 | 6 |
| D8-42M s1 | 48 | 52 | 7 | 11 |
| D8-42M s2 | 48 | 51 | 4 | 7 |
| D8-84M s1 | 45 | 42 | 7 | 4 |
| D8-84M s2 | 46 | 41 | 7 | 2 |
| G4-42M s1 | 50 | 52 | 5 | 7 |
| G4-42M s2 | 46 | 46 | 7 | 7 |
| R-LN-21M s1 | 60 | 56 | 10 | 6 |
| R-LN-21M s2 | 61 | 62 | 7 | 8 |
| R-LN-42M s1 | 52 | 53 | 6 | 7 |
| R-LN-42M s2 | 51 | 57 | 4 | 10 |
