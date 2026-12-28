# Programme C · Pretrained benchmark results

**28 December 2026 · Evaluation authorized.** [Scoring order](../../handoff/notes_from_director/2026-12-28_programme_c_pretrained_evaluation.md) · [Verified checkpoints](v032_training_table.md) · [Per-seed results](v032_pretrained_evaluation.csv)

**Status at registration** — 12 final checkpoints verified. No benchmark outcomes reported yet. A dash means pending. A measured zero requires a completed attempt.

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
| D4-42M | 1 | — | — | — |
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
