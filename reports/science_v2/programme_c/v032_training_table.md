# Programme A–C v0.3.2 fits: aggregate training table (Science, started 2026-12-27 16:55)

**Source:** Zahedi's completion reports in reports/track_d2/STATUS.md at 3f1c36c7: check-ins 450, 458, 468 and 475
(director 3838e0cd).
- Aggregates only. No checkpoint access, no scoring.
- **These are training diagnostics, not prover performance.** The losses are in-sample on repeated data, because
  there is no validation slice by the owner's order.

## Completed fits (11 of 12; stages A and B complete)

| arm | seed | check-in | updates | pass steps | mean training loss, passes 1 / 2 / 3 / 4 | wall s | peak GiB | params | pass-4 final reload |
|---|---:|---:|---:|---|---|---:|---:|---:|---|
| D8-42M | 1 | 450 | 72,502 | 18,125 / 18,125 / 18,126 / 18,126 | 0.7257 / 0.3891 / 0.2254 / **0.1262** | 10,459 | 3.22 | 42,291,328 | verified, optimizer present |
| D8-42M | 2 | 468 | 72,502 | 18,125 / 18,125 / 18,126 / 18,126 | 0.7271 / 0.3866 / 0.2212 / **0.1231** | 10,458 | 3.22 | 42,291,328 | verified, optimizer present |
| R-LN-42M | 1 | 458 | 72,502 | 18,125 / 18,125 / 18,126 / 18,126 | 0.7688 / 0.4612 / 0.3191 / **0.2212** | 14,834 | 6.94 | 42,188,160 | verified, optimizer present |
| R-LN-21M | 1 (retry 2b) | 475 | 72,502 | 18,125 / 18,125 / 18,126 / 18,126 | 0.7957 / 0.4981 / 0.3776 / **0.2926** | 11,898 | 4.76 | 21,286,784 | verified, optimizer present |
| R-LN-42M | 2 | 477 | 72,502 | 18,125 / 18,125 / 18,126 / 18,126 | 0.7616 / 0.4597 / 0.3195 / **0.2231** | 14,823 | 6.94 | 42,188,160 | verified, optimizer present |
| R-LN-21M | 2 | 478 | 72,502 | 18,125 / 18,125 / 18,126 / 18,126 | 0.7952 / 0.5006 / 0.3792 / **0.2935** | 9,938 | 4.76 | 21,286,784 | verified, optimizer present |
| D4-42M | 1 | 484 | 72,502 | 18,125 / 18,125 / 18,126 / 18,126 | 0.7333 / 0.4134 / 0.2497 / **0.1473** | 10,509 | 2.59 | 42,186,368 | verified, optimizer present; goal_join via the sidecar (pre-patch fit.py) |
| D4-42M | 2 | 485 | 72,502 | 18,125 / 18,125 / 18,126 / 18,126 | 0.7342 / 0.4190 / 0.2566 / **0.1532** | 7,950 | 2.60 | 42,186,368 | verified, optimizer present; goal_join via the sidecar |
| G4-42M | 1 (run2) | 511 | 72,502 | 18,125 / 18,125 / 18,126 / 18,126 | 0.7358 / 0.4161 / 0.2524 / **0.1489** | 11,266 | 2.63 | not restated (same shapes as D4-42M) | verified, optimizer present; goal_join newline in settings |
| G4-42M | 2 | 518 | 72,502 | 18,125 / 18,125 / 18,126 / 18,126 | 0.7344 / 0.4170 / 0.2540 / **0.1508** | 9,150 | 2.64 | not restated | verified, optimizer present; goal_join newline in settings |
| D8-84M | 1 | 529 | 72,502 | 18,125 / 18,125 / 18,126 / 18,126 | 0.6960 / 0.3455 / 0.1781 / **0.0920** | 15,660 | 4.94 | 83,981,184 | verified, optimizer present (99 entries); goal_join newline in settings; foreign_seen false |

- **Interrupted first R-LN-21M s1 attempt:** stopped cleanly and charged 534 CPU-s. It is a cost entry only and is not
  used for analysis.
- **G4-42M s1 attempt (check-in 486):** stopped cleanly after 101 s with no checkpoint. Cost entry only.
- **Concurrency:** wall times are under 3-way GPU concurrency, so they are not clean throughput figures.

**Running at check-in 531 (Zahedi reports):**
- D8-84M s2: step 43,500 in pass 3; pass-2 mean 0.3406 (s1: 0.3455). Projected completion about 05:37 CET.

**Pending:** D8-84M s2 only. All 12 fits are dispatched.

## Reconciliation (Science check)

| item | expected | reported | status |
|---|---|---|---|
| occurrences per fit | 4 × 1,160,027 = 4,640,108 | 4,640,108 | ✓ |
| batch carry across passes | remainders 27 → 54 → 17 → 44 | 27 → 54 → 17 → 44 | ✓ (recomputed) |
| updates | 72,501 full + 1 partial of 44 = 72,502 | 72,502 | ✓ |
| pass markers | 18,125 / 36,250 / 54,376 / 72,502 | the same, all 4 fits | ✓ |
| common encoder | the same rows in every arm | every arm is 2 embedding rows fewer than arms.json (435 vs 437) | ✓ consistent |
| seed agreement, D8-42M | — | pass-4 loss 0.1262 vs 0.1231 (2.5%) | ✓ |
| seed agreement, R-LN-42M | — | 0.2212 vs 0.2231 (0.9%) | ✓ |
| seed agreement, R-LN-21M | — | 0.2926 vs 0.2935 (0.3%) | ✓ |
| seed agreement, D4-42M | — | 0.1473 vs 0.1532 (4.0%) | ✓ |
| seed agreement, G4-42M | — | 0.1489 vs 0.1508 (1.3%) | ✓ |
| D8-84M s1 occurrences / updates / markers | 4,640,108 / 72,502 / 18,125·36,250·54,376·72,502 | the same (check-in 529) | ✓ |
| D8-84M s1 params | D4-42M (42,186,368) + 4 blocks at d896/ffn4032 = 4 × 10,448,704 (4d² + 2·d·ffn + biases and LN 12,096) = 83,981,184 | 83,981,184 | ✓ (recomputed) |
| seed agreement, D8-84M | — | pending s2 | — |

**No mismatches found.**

**Vocabulary clarification, answered by Zahedi at 478:**
- There is **no GSEP token**. The vocabulary is 431 characters (min count 20) plus 4 controls (PAD, SEP, EOS, UNK),
  giving 435 rows.
- The ordered goals of a state are **joined as plain text**, so the join character is an ordinary vocabulary
  character. The last 1,200 characters of the joined text are kept. SEP separates goal from tactic.
- **Protocol deviation** from the Science v0.3 note §2 (GSEP between goals), recorded and **accepted for these fits**:
  - it is identical in every arm, so no contrast is biased;
  - the owner's direct-training order fixed the recipe.
- **Required for any later search:** the search harness must build multi-goal prompts with **the same join string and
  the same 435-row encoder** as training. A mismatch would be a train–evaluation shift that differs from the
  historical C0 and B2 harness.
  - **Done** (Zahedi check-in 480): the join string is newline (U+000A). It is stored as sidecar metadata with the
    checkpoints, and future checkpoints record it.

## Reading (training diagnostics only)

- **In-sample loss falls steeply over the four passes:**
  - D8-42M: by a factor of 5.8 from pass 1 to pass 4;
  - R-LN-42M: 3.5;
  - R-LN-21M: 2.7.
- **Pass-4 order:** D8-84M s1 (0.092) < D8-42M (0.12) < R-LN-42M (0.22) < R-LN-21M (0.29). This is the order of memorization
  capacity, so it says nothing about verified solving.
  - **Caveat:** with repeated data and no validation slice, a lower pass-4 training loss can mean more
    over-fitting.
  - B2 (historical corpus, about 505k pairs) found D8-42M's held-out NLL best at about 2.5 passes.
  - These fits see 1.16 M occurrences per pass, so it is unknown where held-out NLL turned.
- **Implication for H1** (R-LN-21M vs D8-42M): the arms differ strongly in how much they fit the training data.
  Any solve difference on the exposed 710 panel will mix generalization with memorization of the panel's own
  files.
  - This strengthens the case, already recorded, for an unexposed endpoint (LVR-Chrono, a proposal only) before any
    H1 claim.

*Updated 2026-12-28 02:56 with fit 11 (D8-84M s1). Earlier: 2026-12-28 00:55 with fit 10 (G4-42M s2). Earlier: 2026-12-27 23:55 with fit 9 (G4-42M s1). Earlier: 2026-12-27 19:55 with fit 8. Earlier: 2026-12-27 19:25 with fit 7. Earlier update: 2026-12-27 17:25 with fits 5 and 6. The table is extended as fits 7–12 report.*
