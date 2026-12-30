# Follow-up A · miniF2F Valid · search seed 41

30 December 2026 · Step 1 complete · Descriptive results with potential training exposure. The v0.3.2 checkpoints trained on all published pairs. No Test results enter this report.

Across 12 cells of 244 targets, cold verifications rose from **495/2,928 at 8 expansions to 617 at 16 and 737 at 32**. The gain was 122 in expansions 9–16 and 120 in 17–32. The 39 original false closes stayed unverified. Of 2,394 eligible searches repeated from scratch, 274 closed and 242 passed cold verification. All 12 cells had zero F1 faults (0%). The D8-42M s1 prefix probe matched on all 50 cases and the separate eight-case engineering smoke was clean. Smoke rows are excluded.

## Architecture means

Each percentage averages two training seeds. Gains and binomial standard errors are in percentage points, using 488 observations per architecture. Differences in rank are descriptive.

| Architecture | 8 (%) | 16 (%) | 32 (%) | SE at 32 | Gain 8 to 32 | Gain SE |
| --- | --- | --- | --- | --- | --- | --- |
| D4-42M | 17.418 | 21.516 | 24.795 | 1.955 | 7.377 | 1.183 |
| D8-42M | 17.828 | 20.492 | 25.0 | 1.96 | 7.172 | 1.168 |
| D8-84M | 15.369 | 19.467 | 22.951 | 1.904 | 7.582 | 1.198 |
| G4-42M | 16.598 | 20.082 | 25.615 | 1.976 | 9.016 | 1.297 |
| R-LN-21M | 17.828 | 23.156 | 26.639 | 2.001 | 8.811 | 1.283 |
| R-LN-42M | 16.393 | 21.721 | 26.025 | 1.986 | 9.631 | 1.335 |

- At 8 expansions, R-LN-21M = D8-42M > D4-42M > G4-42M > R-LN-42M > D8-84M.
- At 16 expansions, R-LN-21M > R-LN-42M > D4-42M > D8-42M > G4-42M > D8-84M.
- At 32 expansions, R-LN-21M > R-LN-42M > G4-42M > D8-42M > D4-42M > D8-84M.

## Cell outcomes

The seed suffix identifies the training seed. The three budget columns give cold verifications. False closes at 8 stayed in the original outcome. Failures in the last column are new verification failures among re-runs.

| Cell | Re-runs | False closes at 8 | 8 | 16 | 32 | New 9–16 | New 17–32 | Failures |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D4-42M s1 | 200 | 1 | 43 | 48 | 56 | 5 | 8 | 3 |
| D4-42M s2 | 198 | 4 | 42 | 57 | 65 | 15 | 8 | 2 |
| D8-42M s1 | 198 | 2 | 44 | 52 | 62 | 8 | 10 | 2 |
| D8-42M s2 | 196 | 5 | 43 | 48 | 60 | 5 | 12 | 2 |
| D8-84M s1 | 201 | 1 | 42 | 51 | 61 | 9 | 10 | 2 |
| D8-84M s2 | 204 | 7 | 33 | 44 | 51 | 11 | 7 | 5 |
| G4-42M s1 | 202 | 2 | 40 | 49 | 64 | 9 | 15 | 6 |
| G4-42M s2 | 200 | 3 | 41 | 49 | 61 | 8 | 12 | 3 |
| R-LN-21M s1 | 196 | 2 | 46 | 57 | 64 | 11 | 7 | 2 |
| R-LN-21M s2 | 199 | 4 | 41 | 56 | 66 | 15 | 10 | 1 |
| R-LN-42M s1 | 199 | 3 | 42 | 56 | 66 | 14 | 10 | 1 |
| R-LN-42M s2 | 201 | 5 | 38 | 50 | 61 | 12 | 11 | 3 |

## Re-run diagnostics and cost

Across the re-runs the harness recorded 564,292 Lean calls, 276 tactic timeouts, 276 restart attempts and nine errors. All nine errors coincide with replay mismatches. No re-run reached 1,800 seconds. Unknown proof states have no separate counter in these records. A missing counter cannot establish a zero rate.

| Cell | Timeouts | Restarts | Errors | Lean calls | Row wall (s) | CPU-h est. | Card-h est. |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D4-42M s1 | 23 | 23 | 0 | 49339 | 23392.61 | 6.543 | 1.96 |
| D4-42M s2 | 22 | 22 | 0 | 45309 | 24102.97 | 6.742 | 2.019 |
| D8-42M s1 | 26 | 26 | 0 | 46380 | 23883.24 | 6.681 | 2.001 |
| D8-42M s2 | 23 | 23 | 0 | 45190 | 24304.05 | 6.798 | 2.036 |
| D8-84M s1 | 20 | 20 | 1 | 47402 | 36883.93 | 10.317 | 3.09 |
| D8-84M s2 | 15 | 15 | 0 | 47208 | 29758.22 | 8.324 | 2.493 |
| G4-42M s1 | 23 | 23 | 0 | 47046 | 29572.89 | 8.272 | 2.478 |
| G4-42M s2 | 15 | 15 | 1 | 48742 | 28961.65 | 8.101 | 2.427 |
| R-LN-21M s1 | 29 | 29 | 2 | 46233 | 28418.31 | 7.949 | 2.381 |
| R-LN-21M s2 | 34 | 34 | 1 | 46563 | 21421.57 | 5.992 | 1.795 |
| R-LN-42M s1 | 19 | 19 | 1 | 47493 | 27714.48 | 7.752 | 2.322 |
| R-LN-42M s2 | 27 | 27 | 3 | 47387 | 30012.45 | 8.395 | 2.515 |

Step 1 used 91.87 charged CPU-hours including the probe, smoke and interrupted intervals. The union of worker intervals per card gives an estimated 27.52 card-hours across cards 0 and 2. Elapsed time from first start through final settlement was 19.66 hours including pauses. Summed row wall time was 91.23 hours across concurrent workers. Reservations span cells and cards are shared, so the per-cell cost estimates allocate the totals in proportion to row wall time. The separate decoder validation adds 886 CPU-seconds and 442.16 seconds of wall time on card 1 to the A budget.

## C3 · Single run and restart portfolio

The single 16-expansion run verified 617. The union of independent eight-expansion runs at search seeds 41 and 42 verified 641. The single run alone verified 92, and the portfolio alone verified 116. The portfolio has the same expansion budget. The original runs lack Lean-call counts and the extension records only whole-search totals. Calls through expansion 16 and portfolio calls are unavailable, so the 20% call-matching test is indeterminate. No four-seed comparison was made.

| Cell | Single 16 | Portfolio 8 + 8 | Single only | Portfolio only |
| --- | --- | --- | --- | --- |
| D4-42M s1 | 48 | 51 | 4 | 7 |
| D4-42M s2 | 57 | 54 | 11 | 8 |
| D8-42M s1 | 52 | 53 | 8 | 9 |
| D8-42M s2 | 48 | 55 | 5 | 12 |
| D8-84M s1 | 51 | 51 | 5 | 5 |
| D8-84M s2 | 44 | 49 | 6 | 11 |
| G4-42M s1 | 49 | 51 | 8 | 10 |
| G4-42M s2 | 49 | 54 | 5 | 10 |
| R-LN-21M s1 | 57 | 60 | 8 | 11 |
| R-LN-21M s2 | 56 | 56 | 11 | 11 |
| R-LN-42M s1 | 56 | 60 | 12 | 16 |
| R-LN-42M s2 | 50 | 47 | 9 | 6 |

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
| H1 | 1 | 8 | 15 / 13 | 15 / 13 | 0.82 | 2.168 | no separation |
| H1 | 2 | 8 | 15 / 17 | 12 / 15 | -0.82 | 2.318 | no separation |
| H1 | 1 | 16 | 19 / 14 | 18 / 13 | 2.049 | 2.351 | no separation |
| H1 | 2 | 16 | 22 / 14 | 19 / 12 | 3.279 | 2.45 | left higher |
| H1 | 1 | 32 | 16 / 14 | 15 / 13 | 0.82 | 2.244 | no separation |
| H1 | 2 | 32 | 23 / 17 | 20 / 16 | 2.459 | 2.587 | no separation |
| H2 | 1 | 8 | 14 / 14 | 15 / 13 | 0.0 | 2.169 | no separation |
| H2 | 2 | 8 | 17 / 12 | 15 / 12 | 2.049 | 2.203 | no separation |
| H2 | 1 | 16 | 20 / 15 | 20 / 13 | 2.049 | 2.421 | no separation |
| H2 | 2 | 16 | 21 / 15 | 17 / 14 | 2.459 | 2.454 | left higher |
| H2 | 1 | 32 | 19 / 14 | 18 / 12 | 2.049 | 2.351 | no separation |
| H2 | 2 | 32 | 23 / 13 | 19 / 13 | 4.098 | 2.445 | left higher |
| H3 | 1 | 8 | 15 / 16 | 15 / 14 | -0.41 | 2.282 | no separation |
| H3 | 2 | 8 | 12 / 16 | 12 / 15 | -1.639 | 2.166 | no separation |
| H3 | 1 | 16 | 19 / 11 | 18 / 10 | 3.279 | 2.235 | left higher |
| H3 | 2 | 16 | 12 / 19 | 12 / 16 | -2.869 | 2.274 | right higher |
| H3 | 1 | 32 | 19 / 9 | 17 / 7 | 4.098 | 2.153 | left higher |
| H3 | 2 | 32 | 15 / 19 | 15 / 17 | -1.639 | 2.387 | no separation |
| H4 | 1 | 8 | 11 / 14 | 10 / 12 | -1.23 | 2.048 | no separation |
| H4 | 2 | 8 | 13 / 14 | 11 / 13 | -0.41 | 2.129 | no separation |
| H4 | 1 | 16 | 17 / 16 | 17 / 16 | 0.41 | 2.354 | no separation |
| H4 | 2 | 16 | 14 / 22 | 12 / 21 | -3.279 | 2.45 | right higher |
| H4 | 1 | 32 | 24 / 16 | 24 / 12 | 3.279 | 2.584 | left higher |
| H4 | 2 | 32 | 15 / 19 | 13 / 17 | -1.639 | 2.387 | no separation |
| H5 | 1 | 8 | 14 / 13 | 14 / 12 | 0.41 | 2.129 | no separation |
| H5 | 2 | 8 | 16 / 15 | 15 / 13 | 0.41 | 2.282 | no separation |
| H5 | 1 | 16 | 18 / 14 | 17 / 13 | 1.639 | 2.316 | no separation |
| H5 | 2 | 16 | 14 / 23 | 12 / 19 | -3.689 | 2.482 | right higher |
| H5 | 1 | 32 | 16 / 10 | 15 / 9 | 2.459 | 2.084 | left higher |
| H5 | 2 | 32 | 15 / 20 | 12 / 16 | -2.049 | 2.421 | no separation |
