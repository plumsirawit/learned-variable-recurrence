# C1 fine-tune drop: diagnosis D0–D3 (report)

29 December 2026 · Science (swart).

**Sources:**
- spec `followup_C1_diagnosis_spec.md`, frozen at `89d713a7` before any score, with Amendment 1 at `bb9f954b`;
- Prover-Euler check-ins 24–26 (`1f42fed2`, `297a77df` on `prover-euler`).

Euler computed every interval privately from per-pair data. Science checked the internal consistency of every aggregate below: pooled means against per-parent values, contrast differences, and the b/c sums against the recorded cells. Nothing was selected on miniF2F.

## Verdict

**The C1 drop comes from the base update: continued training on the already-fit replay stream over-fits it.**
- Unseen-data loss rises while in-sample loss falls, in every parent, in both arms, and more in round 2 than in round 1. That is the spec's **memorization signature**.
- It is **not a re-heat**: pass 4 ended at the 3e-5 cosine floor.
- It is **not a decoding effect**: D3's "sharper" reading is not met, and there is no parse drop.

The self-training data is not the cause. The student is slightly *less* damaged than its control on unseen data.

**Combined reading (spec §"Order, combination"):** D0 memorization together with the D2 memorization signature means **over-training on replay is the cause**.

## D0 · audit

- **Learning rate:** the end-of-pass-4 lr was 3e-5 for all 4 parents, which is the cosine floor (peak 3e-4, 72,502 steps). C1's constant 3e-5 continued the floor; it was **not a re-heat**.
- **Optimizer:** the AdamW moments and step count resumed from pass 4. Betas, weight decay and clipping are identical to the fit.
- **Replay stream:** it is the same 1,160,027 occurrences the parents saw 4 times. The two rounds add about 22% of a fifth pass.
- **Replay loss:** the control's replay loss is below the parent's late pass-4 level in **4 of 4** parents (relative, control r2: −21%, −29%, −2.7%, −16%). That is the **memorization reading** (threshold 2%).
  - Caveat: the parent logs hold sparse single-batch losses, so the windows are Euler's (Amendment A2).

## D1 · control vs parent (existing Valid seed-41 records)

| arm vs parent | pooled b / c | two-sided exact p |
|---|---|---|
| control r1 | 39 / 50 | 0.29 |
| **control r2** | **29 / 51** | **0.018** |
| student r1 | 37 / 45 | 0.44 |
| student r2 | 33 / 50 | 0.078 |

- The per-parent counts reproduce the recorded cells (for example 174 − 51 + 29 = 152).
- The control's drop is significant by round 2. R-LN-21M s2 is the one parent whose control is at or above its parent (12 / 9).
- This is descriptive. miniF2F was not used for any choice.

## D2 · teacher-forced NLL per tactic token

- **Post-pin slice:** Mathlib `e06742a`, 644 declarations, 160 files, 9,047 pairs, after 165 pairs identical to training pairs were dropped. The rendering-parity gate passed 320 / 320.
- **D2-ref:** 20,000 train-partition pairs.
- **Interval:** cluster bootstrap with 2,000 resamples, 90% percentile.

| Δ NLL (nats/token; positive = worse) | post-pin, pooled [90%] | per parent (D8 s1 / D8 s2 / R-LN s1 / R-LN s2) | D2-ref, pooled [90%] |
|---|---|---|---|
| **control r2 − parent** | **+0.074 [+0.069, +0.079]** | +0.111 / +0.120 / +0.031 / +0.034 | **−0.0051 [−0.0056, −0.0047]** |
| control r1 − parent | +0.051 [+0.047, +0.054] | +0.075 / +0.087 / +0.025 / +0.016 | −0.0032 |
| student r1 − parent | +0.049 [+0.045, +0.052] | +0.070 / +0.081 / +0.025 / +0.019 | −0.0012 |
| student r2 − parent | +0.065 [+0.061, +0.069] | +0.095 / +0.106 / +0.029 / +0.031 | −0.0023 |
| student r2 − control r2 | −0.009 [−0.010, −0.008] | −0.016 / −0.015 / −0.002 / −0.003 | +0.0028 |

- **"rises"** holds: the pooled interval excludes 0 and all 4 parents are above 0.
- With D2-ref below 0 and its interval excluding 0, the result is the **memorization signature**.
- The damage grows with the number of updates: r1 < r2 in both arms.
- The self pairs slightly counteract it: the student is less damaged than the control on unseen data and fits the replay less closely.

**Architecture observation** (descriptive, not a C1 endpoint; confounded by parameter count, 42M vs 21M):
- Parent NLL on the post-pin slice is 1.31 / 1.33 for D8 against **0.84 / 0.85 for R-LN**.
- On the train reference it is 0.092 / 0.090 for D8 against 0.234 / 0.234 for R-LN.
- So **D8 fits its training data more tightly and generalizes worse to unseen Mathlib.**
- C1's continued training also hurts D8 about 3.5× more.

This matches H1's direction on miniF2F and D3's pattern below. It is worth a matched-size check before any claim.

## D3 · sampling sharpness

**Setup:**
- D3-train: 2,000 states, one per seeded train file. That is stricter than the spec's one per declaration, and accepted.
- D3-post: 644 states.
- Decoding: k = 8, T = 1, the C1 decoder.

**Results, control r2 − parent (D8 s1 / D8 s2 / R-LN s1 / R-LN s2):**
- **Entropy rate (train):** −0.035 / −0.018 / −0.020 / −0.005.
- **Distinct share (train):** −0.041 / −0.032 / +0.006 / +0.005.
- **Parse share:** within ±0.03, with mixed signs.

**Readings:**
- **"sharper": not met.** It holds in 2 of 4 parents (both D8), where the spec requires 3. The R-LN controls are not less diverse.
- **"parse drop": 0 of 4.**

Students and round 1 show the same pattern. Sampling sharpness may add to the D8 drop, but it does not explain the effect across parents.

## Implications (fixed in advance by the spec)

- **D2 "rises" and the memorization signature:** the C1b learning rate and update count must keep post-pin NLL at or below the parent's. The result favours fewer updates and no further passes over the replay stream, rather than a pure lr change.
- **D3 not sharper:** the decoder stays as it is. No temperature or k change is motivated.
- These readings are written into the C1b preregistration (§0), which restarts every round from the parent and stops on held-out post-pin NLL.

**Cost:** tracing about 0.5 core-h of 30 (plus about 6 core-h of dumps and environment builds). Scoring about 1.5 GPU-h of 3.
