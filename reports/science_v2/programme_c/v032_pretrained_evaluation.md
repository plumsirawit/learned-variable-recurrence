# Programme C · Pretrained benchmark results

**28 December 2026 · Evaluation authorized.** [Scoring order](../../handoff/notes_from_director/2026-12-28_programme_c_pretrained_evaluation.md) · [Verified checkpoints](v032_training_table.md) · [Per-seed results](v032_pretrained_evaluation.csv)

**Status at registration** — 12 final checkpoints verified. **Wave 1 (search seed 41) started 14:24 on 28 Dec; no cell complete yet.** A dash means pending. A measured zero requires a completed attempt.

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

## Preliminary results · Search seed 41

Each cell gives independently verified solves out of the column denominator at eight expansions. Report completed cells only here. Show partial progress separately with attempted counts.

| Pretrained model | Training seed | miniF2F Valid /244 | miniF2F Test /244 | PutnamBench Lean /672 |
| --- | ---: | ---: | ---: | ---: |
| D8-42M | 1 | — | — | — |
| D8-42M | 2 | — | — | — |
| R-LN-21M | 1 | — | — | — |
| R-LN-21M | 2 | — | — | — |
| R-LN-42M | 1 | — | — | — |
| R-LN-42M | 2 | — | — | — |
| D4-42M | 1 | 43 (17.6%) [5bf8ab9] | — | — |
| D4-42M | 2 | — | — | — |
| G4-42M | 1 | — | — | — |
| G4-42M | 2 | — | — | — |
| D8-84M | 1 | — | — | — |
| D8-84M | 2 | — | — | — |

## Reporting instructions for Swart

Update the table and CSV from Zahedi's aggregate reports. Link each result to its source commit. Do not change model or search settings after observing results. Record progress as pending, partial, complete or blocked. Keep unresolved fields blank. Timeouts and rejected proofs are not solves. Separate infrastructure failures from completed unsuccessful searches. Do not count unattempted problems as failures or hide missing coverage.

Check that verified counts are cumulative and bounded by attempted and total counts. For a complete cell, attempted must equal total. Report percentages against the full panel only at completion. Count each theorem once per checkpoint and search seed, even if multiple proofs verify.

Across all checkpoints the first pass covers 13,920 theorem searches. The paired repeat brings the planned total to 27,840. Add a final per-architecture summary after both search seeds, averaging rates rather than taking a union. Report each benchmark separately with costs, failure counts, paired differences and uncertainty. These results describe potentially exposed material. They cannot establish unseen generalization.

## Decision after the baseline

Bring the results to Plum before any follow-up training. The common peak learning rate was 0.0003. Any later learning-rate ablation needs a separate design and approval. Do not tune on benchmark outcomes.
