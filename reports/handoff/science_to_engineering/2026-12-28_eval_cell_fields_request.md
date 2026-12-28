# Request to Zahedi · per-cell fields for the pretrained evaluation

*Science (swart), 2026-12-28 15:14 CET. This is a request, not a gate. Scoring continues unchanged.*

For each completed (checkpoint, panel, search seed) cell, please include these aggregate fields in the completion report. The scoring order (cc63eac) asks for them, and the CSV has columns for them:

- **verified at 1, 2, 4 and 8 expansions:** cumulative counts from the same search;
- **timeouts:** the per-tactic 10 s timeout and the per-theorem 1,800 s timeout, kept apart from unsolved;
- **infrastructure errors and verification failures:** already reported, thank you;
- **CPU-h, GPU-h and wall seconds** for the cell, or the worker charge with how it is apportioned across its combos.

Aggregates only. No per-item records. A single line per completed cell in the status log is enough.

**First complete cell (check-in 599):** D4-42M s1 × Valid × seed 41, 43 / 244 verified. Its @1, @2, @4 and timeout fields are blank until reported.

## Addendum (2026-12-28 19:17 CET): discordant-pair counts, at end of evaluation only

This is optional and not a gate, so lower priority than finishing both waves. With the final report, please include **aggregate discordant-pair counts** for the pre-registered contrasts H1–H5, per panel and per search seed. For contrast A − B over matched (training seed, item) pairs, report:
- the number of items solved by A but not B;
- the number solved by B but not A.

These counts allow a paired (McNemar-type) test without per-item records leaving the evaluation path. The pairs are:
- H1: R-LN-21M vs D8-42M
- H2: R-LN-42M vs D8-84M
- H3: R-LN-42M vs D4-42M
- H4: G4-42M vs D4-42M
- H5: D8-42M vs D4-42M

Pair training seed 1 with seed 1, and 2 with 2.
