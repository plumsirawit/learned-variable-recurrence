# Programme C · Pretrained benchmark results

**28 December 2026 · Evaluation authorized.** [Scoring order](../../handoff/notes_from_director/2026-12-28_programme_c_pretrained_evaluation.md) · [Verified checkpoints](v032_training_table.md) · [Per-seed results](v032_pretrained_evaluation.csv)

**Status at registration** — 12 final checkpoints verified. **Wave 1 (search seed 41) started 14:24 on 28 Dec. Wave 1 (seed 41) completed 2026-12-28 23:49 and wave 2 (seed 42) completed 2026-12-29 07:59: all 48 of 48 miniF2F cells are complete (12 checkpoints × Valid and Test × 2 search seeds).** **PutnamBench was dropped by owner decision on 28 Dec (director 4b19657); the remaining panels are miniF2F Valid and Test, with both seeds.** A dash means pending. A measured zero requires a completed attempt.

**Experiment report (29 Dec):** [minif2f_pretrained_report.md](minif2f_pretrained_report.md) freezes the budget-8 comparison of all 48 cells. Follow-up A and the paired tests are reported separately.

## Protocol record (Science)

Fixed before any outcome was reported. These apply identically to all 72 cells.

- **Generation cap 192 code points per tactic.** This is a fixed protocol deviation from the 160 figure in
  [evaluation.md §3](evaluation.md), which described the measured B2 harness rather than a rule.
  - **Origin** (Zahedi check-in 594, f5520a7): the v0.3.2 training recipe chunks every tactic at 192 code points,
    with EOS only on the final chunk, so generation beyond 192 is untrained.
  - It was kept unchanged in every cell, per director 51133e0.
- **Goal rendering** (Zahedi check-in 593, 61a3037):
  - Meta.ppGoal with toString at width 120, with newline multi-goal join, as in training.
  - Byte-identical across Lean v4.24.0, v4.33.1 and v4.37.0-rc2 on non-benchmark fixtures.
- **Roster** (check-in 593): 244 / 244 / 672 validated against this record's denominators, with no discrepancy.
- **PutnamBench ceiling note:** 245 of the 672 targets depend on a sorried answer definition and cannot be closed by
  tactic search. Zahedi reports they are unclosable, verified empirically.
  - They stay in the denominator and are attempted and recorded as unsolved (director 51133e0).
  - The attainable maximum is therefore **427 / 672 (63.5%)** for every arm. Read PutnamBench rates against this.
- **Infrastructure errors** (driver crash, restart, or a timeout before the first expansion) are counted apart from
  searches that were attempted but not solved.

## Progress

| time | source | state |
| --- | --- | --- |
| 2026-12-28 14:24 | Zahedi check-in 594 (f5520a7) | Wave 1 (seed 41) started on one L40S. First worker: D4-42M s1 on miniF2F Valid. First 8 searches mean 10.4 s, 8 / 8 expansions each, 0 solves, 0 infrastructure errors. Zahedi projects about 80 worker-hours for both waves, about 7–10 h wall with 8–12 workers. |
| 2026-12-28 14:35 | Zahedi check-in 595 (589f891) | All three cards yielded voluntarily, and the pool now has 7 workers over 36 dealt (checkpoint, panel) combos. Zahedi corrects the ETA: per-card throughput is GPU-bound at about 0.107 searches/s, so both waves need about 24 h wall. Projected completion is about 18:00–19:00 CET on 29 Dec, at about 305–310 of 320 CPU-h. This supersedes the 7–10 h figure above. |
| 2026-12-28 14:50 | Zahedi check-in 597 (7421fd9) | Pool totals for seed 41: 445 searches, 52 solved, all 52 independently verified, 0 infrastructure errors. Every combo in progress is on miniF2F Valid. The lead combo D4-42M s1 Valid is at 142 / 244 with 15 verified. Pool totals mix checkpoints, so they are progress only, not a rate. |
| 2026-12-28 15:09 | Zahedi check-in 599 (5bf8ab9) | **First complete cell:** D4-42M s1 × miniF2F Valid × seed 41. 244 / 244 attempted, 44 solved in search, **43 independently verified (17.6%)**, 1 verification failure (an unknown identifier on cold re-elaboration; check-in 598), 0 infrastructure errors, worker charge 0.73 CPU-h. Verified counts at 1, 2 and 4 expansions and timeouts are not yet reported, so they are blank and requested. All 36 wave-1 combos are now covered by 8 workers. Pool totals: 765 searches, 97 verified. |
| 2026-12-28 15:18–18:07 | Zahedi check-ins 600–617 (7096918 … efefc04) | Cells 2–15 complete, with full field sets. The fields for cell 1 were completed at check-in 600. At 617 the pool stood at 4,127 searches, 642 verified, 51 verification failures (7.4% of solves) and 0 infrastructure errors. Of the miniF2F Valid cells, only R-LN-42M s1 is outstanding. |
| 2026-12-28 18:48–18:58 | Zahedi check-ins 622–623 (c7005e3, 67b788a) | Cells 16–18 complete: R-LN-21M s1 Test, **R-LN-42M s1 Valid (the last Valid cell)** and G4-42M s2 Test. "G-44-2M" in check-in 623 reads as G4-42M (run g442m_s2_run1). **The miniF2F Valid block is complete at 12 / 12.** Zahedi plans to re-deal the remaining combos and wave 2 to a 3-worker pool when the worker bounds expire, about 22:28–23:07 CET. |
| 2026-12-28 19:40 | Zahedi check-in 627 (9ee3346) | Cell 19 complete: G4-42M s1 Test. Director 1da57b6 raises Zahedi's CPU ceiling from 320 to 400 h, to shorten wall time with no protocol change. Zahedi plans to keep about 7 workers (about 3 per card) at the 22:30 re-deal. PutnamBench combos are underway with 0 solves so far, which Zahedi expects. |
| 2026-12-28 19:57 | Zahedi check-in 629 (d036c55) | Cell 20 complete: D8-42M s2 Test, 43/244 verified (17.6%), 6 verification failures, 0 infrastructure errors. Pool: 5,656 searches, 841 verified, 7.4% verification failures. |
| 2026-12-28 20:47 | Zahedi check-in 634 (1ba5991) | Cell 21 complete: D8-84M s1 Test, 32/244 verified (13.1%). First PutnamBench search solves: 2 of 822 attempted, both verification failures, so 0 verified so far. Zahedi attributes them to the check-in 603 false-close class. |
| 2026-12-28 21:58 | Zahedi check-in 641 (6758f18) | Cell 22 complete: D8-84M s2 Test, 35/244 verified (14.3%), 7 verification failures. Zahedi reports that the re-deal projection exceeds 400 CPU-h at 7 workers, so the pool will be reduced at bound expiry (check-in 642). |
| 2026-12-28 22:18–22:59 | Zahedi check-ins 643–647 (47c1c2a … e076212) | No new cells (22 of 72). Six wave-1 workers exited at their bounds (CPU 240.073 of 400 h). Zahedi reports another account took cards 0 and 1 at about 22:53, and they were left alone. The re-deal follows director 0f6ca47: the miniF2F remainder first. The two paused wave-1 Test cells (R-LN-42M s1 and s2) stand at 172 and 98 of 244. Pool at 22:57: 7,098 rows, 997 solved, 919 cold-verified, 78 verification failures, 0 infrastructure errors, 0 clock expiries. PutnamBench aggregate: 1,460 attempted, 2 solved, 0 verified, 2 verification failures. |
| 2026-12-28 23:30 | director 4b19657 (owner decision) | **PutnamBench dropped from Programme C.** Zahedi stops at the current combo boundary and starts no further PutnamBench combo. Programme C panels are now miniF2F Valid and Test, with both search seeds. See "PutnamBench: dropped" below. |
| 2026-12-28 23:28 | Zahedi check-in 650 (d7ddc3c) | Cell 23 complete: R-LN-42M s1 Test, 45/244 verified (18.4%), @1/2/4/8 = 21/27/33/45, 49 solved, 4 verification failures, 3 tactic timeouts, 0 infrastructure errors, wall 9,996 s. Recorded by the Science successor. |
| 2026-12-28 23:49 | Zahedi check-in 652 (d697d16) | **Cell 24 complete, so wave 1 is complete (24/24 miniF2F cells, seed 41):** R-LN-42M s2 Test, 42/244 verified (17.2%), @1/2/4/8 = 17/27/32/42, 50 solved, 8 verification failures, 9 tactic timeouts, 0 infrastructure errors, wall 8,220 s. Zahedi CPU 248 of 400 h. Wave-2 Valid is in progress. |
| 2026-12-28 23:58 | Zahedi check-in 653 (b64fbd7) | Cell 25 complete: D4-42M s1 Valid seed 42, 39/244 verified (16.0%), @1/2/4/8 = 25/31/34/39, 41 solved, 2 verification failures, 4 tactic timeouts, 0 infrastructure errors, wall 2547 s. First wave-2 cell. |
| 2026-12-29 00:08 | Zahedi check-in 654 (9e1f356) | Cell 26 complete: D4-42M s2 Valid seed 42, 42/244 verified (17.2%), @1/2/4/8 = 23/30/32/42, 44 solved, 2 verification failures, 6 tactic timeouts, 0 infrastructure errors, wall 2612 s. |
| 2026-12-29 00:24 | director bbb9534 | Follow-up A's ≤ 150 CPU-h is additional to the evaluation's 400 h. Zahedi's guard stays at 400 h for the 48 miniF2F cells, then rises to 550 h for A only after wave 2, with unused evaluation hours carrying over and a hard stop at 550 h. |
| 2026-12-29 00:38 | Zahedi check-in 657 (b973bd4) | Cell 27 complete: D8-42M s1 Valid seed 42, 42/244 verified (17.2%), @1/2/4/8 = 21/29/36/42, 43 solved, 1 verification failures, 9 tactic timeouts, 0 infrastructure errors, wall 2789 s. |
| 2026-12-29 00:38 | Zahedi check-in 657 (b973bd4) | Cell 28 complete: D8-42M s2 Valid seed 42, 44/244 verified (18.0%), @1/2/4/8 = 14/22/29/44, 49 solved, 5 verification failures, 6 tactic timeouts, 0 infrastructure errors, wall 2532 s. |
| 2026-12-29 01:08 | Zahedi check-in 660 (7ed99d8) | Cell 29 complete: D8-84M s1 Valid seed 42, 41/244 verified (16.8%), @1/2/4/8 = 19/28/35/41, 43 solved, 2 verification failures, 11 tactic timeouts, 0 infrastructure errors, wall 3470 s. |
| 2026-12-29 01:28 | Zahedi check-in 662 (3ee1e52) | Cell 30 complete: G4-42M s1 Valid seed 42, 39/244 verified (16.0%), @1/2/4/8 = 20/25/33/39, 45 solved, 6 verification failures, 9 tactic timeouts, 0 infrastructure errors, wall 2681 s. |
| 2026-12-29 01:48 | Zahedi check-in 664 (45520ed) | Cell 31 complete: D8-84M s2 Valid seed 42, 42/244 verified (17.2%), @1/2/4/8 = 18/25/32/42, 47 solved, 5 verification failures, 8 tactic timeouts, 0 infrastructure errors, wall 3916 s. |
| 2026-12-29 01:48 | Zahedi check-in 664 (45520ed) | Cell 32 complete: G4-42M s2 Valid seed 42, 44/244 verified (18.0%), @1/2/4/8 = 20/26/35/44, 50 solved, 6 verification failures, 2 tactic timeouts, 0 infrastructure errors, wall 2613 s. |
| 2026-12-29 02:09 | Zahedi check-in 666 (092f740) | Cell 33 complete: R-LN-21M s2 Valid seed 42, 40/244 verified (16.4%), @1/2/4/8 = 15/26/33/40, 40 solved, 0 verification failures, 11 tactic timeouts, 0 infrastructure errors, wall 2610 s. |
| 2026-12-29 02:40 | Zahedi check-in 669 (a9cac1e) | Cell 34 complete: R-LN-21M s1 Valid seed 42, 53/244 verified (21.7%), @1/2/4/8 = 17/25/35/53, 54 solved, 1 verification failures, 6 tactic timeouts, 0 infrastructure errors, wall 3089 s. |
| 2026-12-29 02:48 | Zahedi check-in 670 (bb8024c) | Cell 35 complete: R-LN-42M s1 Valid seed 42, 50/244 verified (20.5%), @1/2/4/8 = 21/30/35/50, 52 solved, 2 verification failures, 7 tactic timeouts, 0 infrastructure errors, wall 3699 s. |
| 2026-12-29 02:48 | Zahedi check-in 670 (bb8024c) | Cell 36 complete: D4-42M s1 Test seed 42, 39/244 verified (16.0%), @1/2/4/8 = 16/25/33/39, 42 solved, 3 verification failures, 7 tactic timeouts, 0 infrastructure errors, wall 2591 s. First wave-2 Test cell. |
| 2026-12-29 03:38 | Zahedi check-in 675 (ea7adb5) | Cell 37 complete: D8-42M s2 Test seed 42, 42/244 verified (17.2%), @1/2/4/8 = 15/23/30/42, 46 solved, 4 verification failures, 7 tactic timeouts, 0 infrastructure errors, wall 2563 s. |
| 2026-12-29 03:38 | Zahedi check-in 675 (ea7adb5) | Cell 38 complete: D4-42M s2 Test seed 42, 40/244 verified (16.4%), @1/2/4/8 = 16/21/28/40, 44 solved, 4 verification failures, 11 tactic timeouts, 0 infrastructure errors, wall 2786 s. |
| 2026-12-29 03:58 | Zahedi check-in 677 (beb8479) | Cell 39 complete: R-LN-42M s2 Valid seed 42, 34/244 verified (13.9%), @1/2/4/8 = 13/19/27/34, 41 solved, 7 verification failures, 10 tactic timeouts, 0 infrastructure errors, wall 4812 s. Wave-2 Valid block complete (12 of 12). |
| 2026-12-29 04:19 | Zahedi check-in 679 (53104cc) | Cell 40 complete: G4-42M s1 Test seed 42, 39/244 verified (16.0%), @1/2/4/8 = 19/23/31/39, 42 solved, 3 verification failures, 7 tactic timeouts, 0 infrastructure errors, wall 2660 s. |
| 2026-12-29 04:38 | Zahedi check-in 681 (fc3c386) | Cell 41 complete: D8-84M s1 Test seed 42, 32/244 verified (13.1%), @1/2/4/8 = 15/21/24/32, 34 solved, 2 verification failures, 6 tactic timeouts, 0 infrastructure errors, wall 3508 s. |
| 2026-12-29 04:48 | Zahedi check-in 682 (b38d4b1) | Cell 42 complete: D8-42M s1 Test seed 42, 36/244 verified (14.8%), @1/2/4/8 = 14/19/27/36, 38 solved, 2 verification failures, 9 tactic timeouts, 0 infrastructure errors, wall 2869 s. |
| 2026-12-29 04:58 | Zahedi check-in 683 (815d04c) | Cell 43 complete: R-LN-21M s2 Test seed 42, 44/244 verified (18.0%), @1/2/4/8 = 18/24/33/44, 48 solved, 4 verification failures, 6 tactic timeouts, 0 infrastructure errors, wall 2570 s. |
| 2026-12-29 05:18 | Zahedi check-in 685 (d6b31a1) | Cell 44 complete: G4-42M s2 Test seed 42, 34/244 verified (13.9%), @1/2/4/8 = 17/19/23/34, 37 solved, 3 verification failures, 9 tactic timeouts, 0 infrastructure errors, wall 2719 s. |
| 2026-12-29 05:50 | Zahedi check-in 688 (513b891) | Cell 45 complete: D8-84M s2 Test seed 42, 33/244 verified (13.5%), @1/2/4/8 = 17/21/25/33, 41 solved, 8 verification failures, 4 tactic timeouts, 0 infrastructure errors, wall 4062 s. |
| 2026-12-29 06:18 | Zahedi check-in 691 (07b99fb) | Cell 46 complete: R-LN-42M s1 Test seed 42, 37/244 verified (15.2%), @1/2/4/8 = 20/25/30/37, 46 solved, 9 verification failures, 3 tactic timeouts, 0 infrastructure errors, wall 3636 s. |
| 2026-12-29 06:42 | Zahedi check-in 693 (236992f) | Cell 47 complete: R-LN-21M s1 Test seed 42, 45/244 verified (18.4%), @1/2/4/8 = 25/27/36/45, 47 solved, 2 verification failures, 16 tactic timeouts, 0 infrastructure errors, wall 2976 s. |
| 2026-12-29 07:59 | Zahedi check-in 701 (d73de85) | Cell 48 complete: R-LN-42M s2 Test seed 42, 46/244 verified (18.9%), @1/2/4/8 = 21/29/36/46, 52 solved, 6 verification failures, 8 tactic timeouts, 0 infrastructure errors, wall 4353 s. Final cell; wave 2 complete (48 of 48). |

## Preliminary results · Search seed 41

Each cell gives independently verified solves out of the column denominator at eight expansions. Report completed cells only here. Show partial progress separately with attempted counts.

| Pretrained model | Training seed | miniF2F Valid /244 | miniF2F Test /244 | PutnamBench Lean /672 (dropped) |
| --- | ---: | ---: | ---: | ---: |
| D8-42M | 1 | 44 (18.0%) [cc69936] | 36 (14.8%) [be7dbde] | — |
| D8-42M | 2 | 43 (17.6%) [01d83da] | 43 (17.6%) [d036c55] | — |
| R-LN-21M | 1 | 46 (18.9%) [efefc04] | 44 (18.0%) [c7005e3] | — |
| R-LN-21M | 2 | 41 (16.8%) [bee58b5] | 50 (20.5%) [5f04b0f] | — |
| R-LN-42M | 1 | 42 (17.2%) [67b788a] | 45 (18.4%) [d7ddc3c] | — |
| R-LN-42M | 2 | 38 (15.6%) [efefc04] | 42 (17.2%) [d697d16] | — |
| D4-42M | 1 | 43 (17.6%) [7096918] | 30 (12.3%) [5f04b0f] | — |
| D4-42M | 2 | 42 (17.2%) [01d83da] | 43 (17.6%) [9d65345] | — |
| G4-42M | 1 | 40 (16.4%) [cc69936] | 42 (17.2%) [9ee3346] | — |
| G4-42M | 2 | 41 (16.8%) [18186a4] | 38 (15.6%) [67b788a] | — |
| D8-84M | 1 | 42 (17.2%) [cc69936] | 32 (13.1%) [1ba5991] | — |
| D8-84M | 2 | 33 (13.5%) [01d83da] | 35 (14.3%) [6758f18] | — |

**Cumulative verified solves at 1 / 2 / 4 / 8 expansions, and failure categories (complete cells, seed 41):**

| model | seed | panel | @1 / @2 / @4 / @8 | solved in search | verification failures | tactic timeouts | infrastructure errors | wall s |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| D8-42M | 1 | miniF2F Valid | 28 / 31 / 37 / 44 | 46 | 2 | 15 | 0 | 5990 |
| D8-42M | 2 | miniF2F Valid | 15 / 22 / 31 / 43 | 48 | 5 | 8 | 0 | 5477 |
| R-LN-21M | 1 | miniF2F Valid | 22 / 31 / 37 / 46 | 48 | 2 | 6 | 0 | 7356 |
| R-LN-21M | 2 | miniF2F Valid | 20 / 25 / 29 / 41 | 45 | 4 | 6 | 0 | 6434 |
| R-LN-42M | 1 | miniF2F Valid | 24 / 28 / 38 / 42 | 45 | 3 | 3 | 0 | 10446 |
| R-LN-42M | 2 | miniF2F Valid | 17 / 19 / 30 / 38 | 43 | 5 | 10 | 0 | 6959 |
| D4-42M | 1 | miniF2F Valid | 24 / 28 / 38 / 43 | 44 | 1 | 8 | 0 | 2617 |
| D4-42M | 2 | miniF2F Valid | 20 / 23 / 28 / 42 | 46 | 4 | 5 | 0 | 5751 |
| G4-42M | 1 | miniF2F Valid | 18 / 23 / 25 / 40 | 42 | 2 | 10 | 0 | 6246 |
| G4-42M | 2 | miniF2F Valid | 21 / 29 / 35 / 41 | 44 | 3 | 3 | 0 | 2664 |
| D8-84M | 1 | miniF2F Valid | 22 / 24 / 28 / 42 | 43 | 1 | 8 | 0 | 6079 |
| D8-84M | 2 | miniF2F Valid | 20 / 26 / 28 / 33 | 40 | 7 | 4 | 0 | 5740 |
| D8-42M | 1 | miniF2F Test | 17 / 22 / 30 / 36 | 42 | 6 | 5 | 0 | 2695 |
| R-LN-21M | 1 | miniF2F Test | 27 / 33 / 39 / 44 | 45 | 1 | 17 | 0 | 4339 |
| R-LN-21M | 2 | miniF2F Test | 20 / 29 / 36 / 50 | 53 | 3 | 8 | 0 | 2707 |
| D4-42M | 1 | miniF2F Test | 19 / 24 / 28 / 30 | 32 | 2 | 4 | 0 | 4611 |
| D4-42M | 2 | miniF2F Test | 20 / 27 / 34 / 43 | 46 | 3 | 12 | 0 | 4744 |
| G4-42M | 2 | miniF2F Test | 16 / 22 / 30 / 38 | 41 | 3 | 7 | 0 | 5349 |
| G4-42M | 1 | miniF2F Test | 22 / 33 / 36 / 42 | 44 | 2 | 11 | 0 | 5389 |
| D8-42M | 2 | miniF2F Test | 23 / 28 / 35 / 43 | 49 | 6 | 9 | 0 | 6322 |
| D8-84M | 1 | miniF2F Test | 17 / 22 / 26 / 32 | 34 | 2 | 6 | 0 | 10207 |
| D8-84M | 2 | miniF2F Test | 17 / 23 / 30 / 35 | 42 | 7 | 5 | 0 | 10578 |
| R-LN-42M | 1 | miniF2F Test | 21 / 27 / 33 / 45 | 49 | 4 | 3 | 0 | 9996 |
| R-LN-42M | 2 | miniF2F Test | 17 / 27 / 32 / 42 | 50 | 8 | 9 | 0 | 8220 |

- **Reconciled (Science):** in every complete cell, @1 ≤ @2 ≤ @4 ≤ @8 ≤ solved ≤ attempted = 244, and solved in search = verified + verification failures exactly.
- **Timeouts:** the CSV `timeouts` column counts per-tactic 10 s timeouts plus per-theorem 1,800 s clock expiries. Clock expiries are 0 in every cell so far.
- **CPU-h and GPU-h:** Zahedi reports these at worker exit, apportioned across a worker's combos by wall share. So far only the first cell has them (0.73 / 0.73).
- **Verification failures** come from false closes that cold re-elaboration rejects (Zahedi check-in 603). The harness stays fixed through both waves (director 83fa1969), and verified counts are the authority.

## First matched block · miniF2F Valid, search seed 41 (complete 2026-12-28 19:17)

All 12 checkpoints are complete: **495 / 2,928 verified (16.9%)**, matching Zahedi's check-in 623 total. There are 0 infrastructure errors and 0 clock expiries. **This is preliminary.** It is one search seed, and the scores are descriptive and potentially exposed.

| architecture | params | verified s1 / s2 (of 244) | mean rate | ± binomial SE | training-seed gap | mean @1 | verification failures |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| D8-42M | 42.3M | 44 / 43 | 17.8% | 1.7 | 1 | 21.5 | 7 |
| R-LN-21M | 21.3M | 46 / 41 | 17.8% | 1.7 | 5 | 21.0 | 6 |
| D4-42M | 42.2M | 43 / 42 | 17.4% | 1.7 | 1 | 22.0 | 5 |
| G4-42M | 42.2M | 40 / 41 | 16.6% | 1.7 | 1 | 19.5 | 5 |
| R-LN-42M | 42.2M | 42 / 38 | 16.4% | 1.7 | 4 | 20.5 | 8 |
| D8-84M | 84.0M | 42 / 33 | 15.4% | 1.6 | 9 | 21.0 | 8 |

**Reading (descriptive):**
- Every architecture lies within 15.4–17.8%, a spread of 2.4 points. That is about one standard error of a difference between two architecture means: unpaired, about 2.4 points from binomial sampling alone. Training-seed gaps reach 9 problems (D8-84M).
- **No architecture separates from the others at seed 41.**
- **Pre-registered contrasts, seed-41 point estimates (left minus right):**
  - H1 R-LN-21M − D8-42M: 0.0 points;
  - H2 R-LN-42M − D8-84M: +1.0;
  - H3 R-LN-42M − D4-42M: −1.0;
  - H4 G4-42M − D4-42M: −0.8;
  - H5 D8-42M − D4-42M: +0.4.
  - All are well inside the noise.
- **Contrast with training loss:** D8-84M had the lowest pass-4 training loss (0.091) but has the lowest Valid rate here, with the largest seed gap. Lower in-sample loss did not turn into more verified solves at this budget.
- **Paired differences need per-item outcomes,** which stay private. A paired (McNemar-type) test therefore needs Zahedi to report discordant-pair counts per contrast. The SEs above are unpaired and conservative.
- **The final per-architecture summary waits for seed 42.** It will average both search seeds and both training seeds, and report Valid and Test separately.

## Wave 1 complete · miniF2F Test, search seed 41 (complete 2026-12-28 23:49)

All 12 Test checkpoints are complete: **480 / 2,928 verified (16.4%)**, with 47 verification failures, 0 infrastructure errors and 0 clock expiries. Valid (495 / 2,928, 16.9%) is reported above, and the two panels are never pooled. **This is preliminary:** it is one search seed, and the SEs are unpaired binomial.

| architecture | verified s1 / s2 (of 244) | mean rate | ± binomial SE | training-seed gap | mean @1 | verification failures |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| R-LN-21M | 44 / 50 | 19.3% | 1.8 | 6 | 23.5 | 4 |
| R-LN-42M | 45 / 42 | 17.8% | 1.7 | 3 | 19.0 | 12 |
| G4-42M | 42 / 38 | 16.4% | 1.7 | 4 | 19.0 | 5 |
| D8-42M | 36 / 43 | 16.2% | 1.7 | 7 | 20.0 | 12 |
| D4-42M | 30 / 43 | 15.0% | 1.6 | 13 | 19.5 | 5 |
| D8-84M | 32 / 35 | 13.7% | 1.6 | 3 | 17.0 | 9 |

**Reading (descriptive):**
- **Spread:** 13.7–19.3%, i.e. 5.6 points, wider than Valid's 2.4.
- **Training-seed gaps** reach 13 problems (D4-42M).
- **Pre-registered contrasts, seed-41 Test point estimates (left minus right),** with the Valid value in brackets:
  - H1 R-LN-21M − D8-42M: +3.1 (Valid 0.0);
  - H2 R-LN-42M − D8-84M: +4.1 (+1.0);
  - H3 R-LN-42M − D4-42M: +2.9 (−1.0);
  - H4 G4-42M − D4-42M: +1.4 (−0.8);
  - H5 D8-42M − D4-42M: +1.2 (+0.4).
- **Noise scale:** the unpaired SE of a difference between two architecture means is about 2.4 points, so the largest Test estimate (H2) is about 1.7 SE. Three of the five contrasts change sign between Valid and Test. **No contrast is established at seed 41.**
- **D8-84M** has the lowest rate on both panels, although it had the lowest training loss.
- **Final per-architecture summaries** wait for seed 42 and Zahedi's discordant-pair counts. The paired tests are preregistered on those.


## Wave 2 complete · all 48 miniF2F cells (complete 2026-12-29 07:59, Zahedi check-in 701)

Both search seeds are now complete on both panels. Search seed 42 gives Valid 510 / 2,928 (17.4%) and Test 467 / 2,928 (15.9%), with 39 and 50 verification failures, 0 infrastructure errors and 0 clock expiries. Seed 41 gave 495 and 480. **The panels are never pooled.**

| architecture | Valid s42 (s1 / s2) | Valid, both seeds | Test s42 (s1 / s2) | Test, both seeds |
| --- | --- | ---: | --- | ---: |
| R-LN-21M | 53 / 40 | 18.4% | 45 / 44 | **18.8%** |
| R-LN-42M | 50 / 34 | 16.8% | 37 / 46 | 17.4% |
| D8-42M | 42 / 44 | 17.7% | 36 / 42 | 16.1% |
| G4-42M | 39 / 44 | 16.8% | 39 / 34 | 15.7% |
| D4-42M | 39 / 42 | 17.0% | 39 / 40 | 15.6% |
| D8-84M | 41 / 42 | 16.2% | 32 / 33 | **13.5%** |

"Both seeds" is the mean over 2 training seeds × 2 search seeds, so 976 searches per architecture and panel.

**Preregistered contrasts, point estimates (left minus right, points of the panel), both search seeds:**

| contrast | Valid | Test | Test seed 41 / seed 42 |
| --- | ---: | ---: | --- |
| H1 R-LN-21M − D8-42M | +0.7 | +2.7 | +3.1 / +2.3 |
| H2 R-LN-42M − D8-84M | +0.6 | +3.9 | +4.1 / +3.7 |
| H3 R-LN-42M − D4-42M | −0.2 | +1.8 | +2.9 / +0.8 |
| H4 G4-42M − D4-42M | −0.2 | +0.1 | +1.4 / −1.2 |
| H5 D8-42M − D4-42M | +0.7 | +0.5 | +1.2 / −0.2 |

**Reading (descriptive; no test result yet):**
- **Seed-to-seed stability on Test:** H1 and H2 keep their sign and size across search seeds. H3, H4 and H5 shrink or flip.
- **Valid disagrees:** on Valid every contrast is within ±0.7 points. The Test-only pattern is not established.
- **Noise scale:** the unpaired binomial SE of a difference between two 976-search means is about 1.7 points. That SE is optimistic, because searches on the same 244 targets are correlated across seeds. So H2 on Test, the largest contrast, is about 2.3 nominal SE, and nothing is claimed before the paired test.
- **D8-84M** is lowest on Test under both seeds, although it had the lowest training loss.
- **R-LN-21M**, the smallest recurrent model, is highest on both panels.
- **What the tests can decide:** miniF2F is a paired **secondary** evaluation. The protocol (`protocol_final_v032.md` §6) fixes an exact McNemar per search seed plus a two-stage interval, and these need Zahedi's per-target discordant-pair counts. **The recurrence conclusion rests on H1 on the dev panel, not on miniF2F.** At these solve rates a null is "not shown", not "no difference". **The counts arrived on 29 Dec (Zahedi check-in 769). The exact McNemar tests are in [minif2f_pretrained_mcnemar.md](minif2f_pretrained_mcnemar.md):** no Valid contrast separates, and on Test H2 favours R-LN-42M at both search seeds (Holm 0.024 / 0.060).


## PutnamBench (dropped 28 Dec, owner note 4b19657): final partial aggregates, descriptive only

PutnamBench work stopped at the combo boundary after owner note 4b19657, and no further combo started in either wave. The final aggregates are derived from Zahedi's end-of-evaluation pool totals (check-in 701, `d73de856`): 13,180 rows, 2,129 solved, 1,952 verified, 177 verification failures. From these, subtract the 48 miniF2F cells: 11,712 rows, 1,952 verified, 175 verification failures and 2,127 solved, from this table. The remainder is PutnamBench:

| attempted | solved | verified | verification failures |
| ---: | ---: | ---: | ---: |
| 1,468 | 2 | **0** | 2 |

- **Per checkpoint, at the stop** (Zahedi check-in 769, `a74d0016`; all search seed 41; every other combination, including all of seed 42, had zero attempts). The values are attempted / search-solved / cold-verified / verification failures:
  - D4-42M s1: 29/0/0/0;
  - D4-42M s2: 232/0/0/0;
  - D8-42M s1: 286/1/0/1;
  - D8-42M s2: 303/1/0/1;
  - D8-84M s1: 618/0/0/0;
  - total: 1,468/2/0/2, which equals the derived aggregate above. The CSV rows carry these counts with status `dropped`.
- This agrees with Zahedi's last direct report at the stop: 1,460+ attempted, 2 solved, 0 verified, 2 verification failures (check-ins 647–648).
- **The attainable ceiling is 427 / 672 (63.5%)**, because 245 targets depend on a sorried answer definition (see above).
- The 2 solves were rejected by the cold verifier. Zahedi attributes them to the known false-close class (check-in 603).
- The searches are spread unevenly over checkpoints, and no checkpoint completed its 672 targets. So these aggregates enter **no contrast** and support no per-architecture rate.

## Preliminary results · Search seed 42

Completed cells only, out of 244 at eight expansions. Valid and Test are never pooled.

| Pretrained model | Training seed | miniF2F Valid /244 | miniF2F Test /244 |
| --- | ---: | ---: | ---: |
| D8-42M | 1 | 42 (17.2%) [b973bd4] | 36 (14.8%) [b38d4b1] |
| D8-42M | 2 | 44 (18.0%) [b973bd4] | 42 (17.2%) [ea7adb5] |
| R-LN-21M | 1 | 53 (21.7%) [a9cac1e] | 45 (18.4%) [236992f] |
| R-LN-21M | 2 | 40 (16.4%) [092f740] | 44 (18.0%) [815d04c] |
| R-LN-42M | 1 | 50 (20.5%) [bb8024c] | 37 (15.2%) [07b99fb] |
| R-LN-42M | 2 | 34 (13.9%) [beb8479] | 46 (18.9%) [d73de85] |
| D4-42M | 1 | 39 (16.0%) [b64fbd7] | 39 (16.0%) [bb8024c] |
| D4-42M | 2 | 42 (17.2%) [9e1f356] | 40 (16.4%) [ea7adb5] |
| G4-42M | 1 | 39 (16.0%) [3ee1e52] | 39 (16.0%) [53104cc] |
| G4-42M | 2 | 44 (18.0%) [45520ed] | 34 (13.9%) [d6b31a1] |
| D8-84M | 1 | 41 (16.8%) [7ed99d8] | 32 (13.1%) [fc3c386] |
| D8-84M | 2 | 42 (17.2%) [45520ed] | 33 (13.5%) [513b891] |

**Cumulative verified solves at 1 / 2 / 4 / 8 expansions, and failure categories (complete cells, seed 42):**

| model | seed | panel | @1 / @2 / @4 / @8 | solved in search | verification failures | tactic timeouts | infrastructure errors | wall s |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| D4-42M | 1 | miniF2F Valid | 25 / 31 / 34 / 39 | 41 | 2 | 4 | 0 | 2547 |
| D4-42M | 2 | miniF2F Valid | 23 / 30 / 32 / 42 | 44 | 2 | 6 | 0 | 2612 |
| D8-42M | 1 | miniF2F Valid | 21 / 29 / 36 / 42 | 43 | 1 | 9 | 0 | 2789 |
| D8-42M | 2 | miniF2F Valid | 14 / 22 / 29 / 44 | 49 | 5 | 6 | 0 | 2532 |
| D8-84M | 1 | miniF2F Valid | 19 / 28 / 35 / 41 | 43 | 2 | 11 | 0 | 3470 |
| G4-42M | 1 | miniF2F Valid | 20 / 25 / 33 / 39 | 45 | 6 | 9 | 0 | 2681 |
| D8-84M | 2 | miniF2F Valid | 18 / 25 / 32 / 42 | 47 | 5 | 8 | 0 | 3916 |
| G4-42M | 2 | miniF2F Valid | 20 / 26 / 35 / 44 | 50 | 6 | 2 | 0 | 2613 |
| R-LN-21M | 2 | miniF2F Valid | 15 / 26 / 33 / 40 | 40 | 0 | 11 | 0 | 2610 |
| R-LN-21M | 1 | miniF2F Valid | 17 / 25 / 35 / 53 | 54 | 1 | 6 | 0 | 3089 |
| R-LN-42M | 1 | miniF2F Valid | 21 / 30 / 35 / 50 | 52 | 2 | 7 | 0 | 3699 |
| D4-42M | 1 | miniF2F Test | 16 / 25 / 33 / 39 | 42 | 3 | 7 | 0 | 2591 |
| D8-42M | 2 | miniF2F Test | 15 / 23 / 30 / 42 | 46 | 4 | 7 | 0 | 2563 |
| D4-42M | 2 | miniF2F Test | 16 / 21 / 28 / 40 | 44 | 4 | 11 | 0 | 2786 |
| R-LN-42M | 2 | miniF2F Valid | 13 / 19 / 27 / 34 | 41 | 7 | 10 | 0 | 4812 |
| G4-42M | 1 | miniF2F Test | 19 / 23 / 31 / 39 | 42 | 3 | 7 | 0 | 2660 |
| D8-84M | 1 | miniF2F Test | 15 / 21 / 24 / 32 | 34 | 2 | 6 | 0 | 3508 |
| D8-42M | 1 | miniF2F Test | 14 / 19 / 27 / 36 | 38 | 2 | 9 | 0 | 2869 |
| R-LN-21M | 2 | miniF2F Test | 18 / 24 / 33 / 44 | 48 | 4 | 6 | 0 | 2570 |
| G4-42M | 2 | miniF2F Test | 17 / 19 / 23 / 34 | 37 | 3 | 9 | 0 | 2719 |
| D8-84M | 2 | miniF2F Test | 17 / 21 / 25 / 33 | 41 | 8 | 4 | 0 | 4062 |
| R-LN-42M | 1 | miniF2F Test | 20 / 25 / 30 / 37 | 46 | 9 | 3 | 0 | 3636 |
| R-LN-21M | 1 | miniF2F Test | 25 / 27 / 36 / 45 | 47 | 2 | 16 | 0 | 2976 |
| R-LN-42M | 2 | miniF2F Test | 21 / 29 / 36 / 46 | 52 | 6 | 8 | 0 | 4353 |
<!-- seed42-k -->

## PutnamBench: dropped by owner decision (28 December, director 4b19657)

- **Reason** (Plum, via the director): 0 verified solves in more than 1,400 attempts, at about four times miniF2F's cost per search. "We can keep ourselves to miniF2F for now."
- **Partial wave-1 aggregate** (descriptive only; it enters no contrast), Zahedi check-in 647 at 22:57:
  - attempted: **1,460** of the 12 × 672 = 8,064 wave-1 targets;
  - solved in search: 2;
  - **verified: 0**;
  - verification failures: 2, attributed by Zahedi to the check-in 603 false-close class.
  - The attainable ceiling is 427 of 672 per cell: 245 targets depend on a sorried answer definition.
  - No PutnamBench cell is complete, so no percentage is reported.
- **Final partial counts** (per combo where Zahedi reports them) will be recorded here from the stop-boundary report.
- **CSV:** the 24 PutnamBench rows carry status `dropped`.

## Reporting instructions for Swart

Update the table and CSV from Zahedi's aggregate reports. Link each result to its source commit. Do not change model or search settings after observing results. Record progress as pending, partial, complete or blocked. Keep unresolved fields blank. Timeouts and rejected proofs are not solves. Separate infrastructure failures from completed unsuccessful searches. Do not count unattempted problems as failures or hide missing coverage.

Check that verified counts are cumulative and bounded by attempted and total counts. For a complete cell, attempted must equal total. Report percentages against the full panel only at completion. Count each theorem once per checkpoint and search seed, even if multiple proofs verify.

Across all checkpoints the first pass covers 13,920 theorem searches. The paired repeat brings the planned total to 27,840. Add a final per-architecture summary after both search seeds, averaging rates rather than taking a union. Report each benchmark separately with costs, failure counts, paired differences and uncertainty. These results describe potentially exposed material. They cannot establish unseen generalization.

## Decision after the baseline

Bring the results to Plum before any follow-up training. The common peak learning rate was 0.0003. Any later learning-rate ablation needs a separate design and approval. Do not tune on benchmark outcomes.
