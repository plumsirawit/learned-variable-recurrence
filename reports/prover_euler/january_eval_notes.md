# January evaluation notes (Prover-Euler / Eagle)

Standing rules for the January 4.37 evaluation harness. Aggregates only; the newest director note takes precedence.

- **Environment:** Lean v4.37.0-rc2 / Mathlib 0c200c9b, with the pe_lean437 shim. Dev-panel targets are plain files (692 usable of 710). miniF2F Test stays reserved.
- **Session driver:** body v2, **sha256 `e7ca8fc10b8d32956d9a5400ac4a01c1502d7e2eb9e0973fb23d36962ed3705d`** (Dante, after check-in 64).
  - The body itself is private.
  - Every cell log must show `body_sha=e7ca8fc10b8d3295`.
- **Accept test:** cold verification (`search._verify`) is the sole accept test, unchanged. v2 changes only the session's E/C decision (check-in 63).
- **Path-divergence caveat:** v2 changes the search path, not only which closes are accepted.
  - In the v2 re-baseline (check-in 64), one item verified under v1 was lost in three cells, because the search under v2 never proposed the proof's second tactic within budget.
  - **Compare per-cell counts only within one driver version.** Never pair a v1 cell with a v2 cell for gained/lost or significance tests.
  - Re-run any v1 reference cell under v2 before comparing.
- **v2 reference numbers (4.37, 12 checkpoints, seed 41, B = 8, k = 8, cached decoder), verified:**

  | panel | D8-42M (6 cells) | R-LN-21M (6 cells) |
  |---|---|---|
  | miniF2F Valid | 293 | 314 |
  | dev panel | 1317 | 835 |

  Solved-but-unverified: 0 in every cell.
