# F2 analysis: rename + shuffle augmentation (5M R-LN-inj)

**Science (Fred, swart), 31 Dec 2026, 22:34 CET.**
- **Spec:** `F2_rename_shuffle_spec.md`, frozen before data.
- **Training:** Zahedi, revision 4 pin `692bade2`, bf16 L40S. A1 runs at 30,000 steps; A0 = F1's B (shared, as the spec allows).
- **Search:** swart, Pilot 1 protocol, gpucoord ticket `f2-search` (19:17–22:26).
- **Analysis:** `scripts/f2_analyze.py`, pinned at `bccedc64` before any F2 search ran.
- Aggregates only. Per-item records stay in `/tmp/lvr-spongn/learnpilots/f2`.

## Headline (plain language)

We trained the 5M prover on proofs where variable names were randomly renamed and the order of hypotheses shuffled (with probability 0.5). The idea was that the model would learn proof structure rather than names.
- **It made no detectable difference to proving.** On 710 held-out Mathlib theorems × 2 seeds, the augmented model verified 99 proofs against 105 for the unaugmented one: −6 of 1,420, p 0.55. The two seeds point in opposite directions.
- **Prediction quality on the original, unrenamed data also did not change detectably:** +0.004 and −0.001 nats/char.
- **Recommendation: do not adopt** for v0.6 or January. The frozen rule says "no detectable difference" means keep the data as is, because names may carry signal. Plum decides adoption.

## Decision readout: verified dev-panel search

Protocol: 710 keys × 2 seeds, S3, k 8, 160 calls, 600 s, prefix states, KV, sample seed 11, r = 3, cold verification.
- The coverage assertion passed: 710 keys and the 23-key fallback set per cell.
- 0 tracebacks; one verify failure per cell.
- One clock-cut item in total, in A1 s2 (0.14%).

| Cell | Seed 1 verified | Seed 2 verified | Pooled /1,420 |
|---|---|---|---|
| A0 (no augmentation; F1 B) | 65 | 40 | 105 |
| A1 (rename + shuffle, p = 0.5) | 53 | 46 | 99 |

| Contrast | A1 only / A0 only | Δ (points) | Per seed | p (exact McNemar) | Exact 95% CI | File bootstrap 95% |
|---|---|---|---|---|---|---|
| **A1 − A0** | 32 / 38 | **−6 (−0.42)** | −1.69 (14 / 26) / +0.85 (18 / 12) | **0.55** | −1.60, +0.79 | −1.97, +0.99 |

- The 687-key sensitivity check, without the prefix fallbacks, is the same: −6, p 0.55.
- **Spec §4 rule:**
  - "helps" requires pooled Δ > 0, p < 0.05 and Δ > 0 in both seeds;
  - "harms" requires Δ < 0 with p < 0.05, or original-dev NLL worse by more than 0.01 in both seeds with search Δ ≤ 0;
  - neither holds, so the verdict is **no detectable difference**.

## Secondary readouts (Zahedi, check-in 910)

| Seed | A0 original-dev NLL (r = 3) | A1 | A1 − A0 |
|---|---|---|---|
| 1 | 0.588158 | 0.592377 | +0.0042 |
| 2 | 0.589243 | 0.588073 | −0.0012 |

- **Over-length fallback** (the revision 4 fix): 3,065 + 3,245 = 6,310 augmented rows reverted to their unaugmented pair, about 0.3–0.4% of augmented rows. This matches the CPU check (0.41%).
  - **The choice:** an over-length augmented row falls back to its unaugmented pair, both together; it is not truncated. This matches the trainer's rule of dropping over-length tactics rather than truncating them, so every target is one the unaugmented pipeline would also train on.
  - At this rate the fix cannot explain the result.
- **The robustness NLL on the renamed copy of dev** was not reported in the aggregates. It is descriptive only.
- **Search cost:** A1 s2 expanded more per theorem (mean wall time 12.0 h vs 8.4–9.1 h per cell, summed over items; Lean calls equal). It was slower, not better.

## Caveats

- **The 5M models solve few panel theorems** (40–65 of 710, against about 120 for the 21M models), so power is low.
- **Seed spread is large:** A0 has 65 vs 40 between training seeds. A real effect of about ±1.5 points cannot be ruled out (CI −1.60, +0.79).
- **Single data snapshot** (v0.3.2-era `mathlib_ds`) and a single p = 0.5.
- **Cost:** training 2.42 card-h and 4.81 core-h, including the failed revision 3 attempt. Search 3.15 GPU-h on swart. Within the F2 cap.

## January

Not adopted; no January item. If revisited, test at 21M+ (higher solve counts give more power), with the renamed-copy NLL reported as the robustness check.
