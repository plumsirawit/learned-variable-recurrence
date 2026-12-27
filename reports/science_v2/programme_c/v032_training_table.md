# Programme A–C v0.3.2 fits: aggregate training table (Science, started 2026-12-27 16:55)

**Source:** Zahedi's completion reports in reports/track_d2/STATUS.md at 3f1c36c7: check-ins 450, 458, 468 and 475
(director 3838e0cd).
- Aggregates only. No checkpoint access, no scoring.
- **These are training diagnostics, not prover performance.** The losses are in-sample on repeated data, because
  there is no validation slice by the owner's order.

## Completed fits (4 of 12)

| arm | seed | check-in | updates | pass steps | mean training loss, passes 1 / 2 / 3 / 4 | wall s | peak GiB | params | pass-4 final reload |
|---|---:|---:|---:|---|---|---:|---:|---:|---|
| D8-42M | 1 | 450 | 72,502 | 18,125 / 18,125 / 18,126 / 18,126 | 0.7257 / 0.3891 / 0.2254 / **0.1262** | 10,459 | 3.22 | 42,291,328 | verified, optimizer present |
| D8-42M | 2 | 468 | 72,502 | 18,125 / 18,125 / 18,126 / 18,126 | 0.7271 / 0.3866 / 0.2212 / **0.1231** | 10,458 | 3.22 | 42,291,328 | verified, optimizer present |
| R-LN-42M | 1 | 458 | 72,502 | 18,125 / 18,125 / 18,126 / 18,126 | 0.7688 / 0.4612 / 0.3191 / **0.2212** | 14,834 | 6.94 | 42,188,160 | verified, optimizer present |
| R-LN-21M | 1 (retry 2b) | 475 | 72,502 | 18,125 / 18,125 / 18,126 / 18,126 | 0.7957 / 0.4981 / 0.3776 / **0.2926** | 11,898 | 4.76 | 21,286,784 | verified, optimizer present |

- **Interrupted first R-LN-21M s1 attempt:** stopped cleanly and charged 534 CPU-s. It is a cost entry only and is not
  used for analysis.
- **Concurrency:** wall times are under 3-way GPU concurrency, so they are not clean throughput figures.

**Running at 475:**
- R-LN-42M s2: pass 3 mean 0.3195; passes 1–3 are 0.7616 / 0.4597 / 0.3195.
- R-LN-21M s2.
- D4-42M s1, the first stage-B fit.

## Reconciliation (Science check)

| item | expected | reported | status |
|---|---|---|---|
| occurrences per fit | 4 × 1,160,027 = 4,640,108 | 4,640,108 | ✓ |
| batch carry across passes | remainders 27 → 54 → 17 → 44 | 27 → 54 → 17 → 44 | ✓ (recomputed) |
| updates | 72,501 full + 1 partial of 44 = 72,502 | 72,502 | ✓ |
| pass markers | 18,125 / 36,250 / 54,376 / 72,502 | the same, all 4 fits | ✓ |
| common encoder | the same rows in every arm | every arm is 2 embedding rows fewer than arms.json (435 vs 437) | ✓ consistent |
| seed agreement, D8-42M | — | pass-4 loss 0.1262 vs 0.1231 (2.5%) | ✓ |

**No mismatches found.**

**One clarification requested from Zahedi:**
- The fits report "vocab 431" with 435 embedding rows.
- Science's v0.3 note specified 5 controls (PAD, SEP, EOS, UNK, GSEP).
- Please confirm whether 431 counts GSEP, or whether the goals use another separator.
- This does not affect any contrast, because the encoder is shared by every arm.

## Reading (training diagnostics only)

- **In-sample loss falls steeply over the four passes:**
  - D8-42M: by a factor of 5.8 from pass 1 to pass 4;
  - R-LN-42M: 3.5;
  - R-LN-21M: 2.7.
- **Pass-4 order:** D8-42M (0.12) < R-LN-42M (0.22) < R-LN-21M (0.29). This is the order of memorization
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

*The table is extended as fits 5–12 report.*
