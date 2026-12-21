# R depth elasticity: exploratory diagnostics (2026-12-21 07:31 CET)

**Exploratory. Not part of the preregistered C0 verdict, which is reported unchanged from sv2_c0_analysis.py.**
- **Scope:** owner request, 21 Dec. Development data only. Existing C0 R checkpoints (lr 1e-3, seeds 1 and 2). No
  training.
- **Compute:** CPU only (CUDA hidden, nice 19) while C0 holds the GPU, about 4 CPU core-h, counted under C0's
  existing authorization and not against the denoising pilot cap.
- **Scripts:** scripts/sv2_r_depth_diag.py and scripts/sv2_r_depth_analysis.py. **Numbers:** r_depth_diagnostics.json.

## Setup

- R = prelude 1 + shared core 2 × r + coda 1.
- Trained with r ~ 1 + Poisson(2), capped at 6, so P(r) = .14 / .27 / .27 / .18 / .09 / .05 for r = 1…6.
- **r ≥ 7 was never seen in training.** r = 6 is seen in 5% of steps.

## 1. Teacher-forced dev NLL by depth

Same 2,000 dev examples as the training-time dev NLL. fp32 on CPU. At r = 3 the values reproduce the logged numbers
exactly (0.6048 / 0.6008).

| r | 1 | 2 | 3 | 4 | 5 | 6 | 8 | 12 |
|---|---|---|---|---|---|---|---|---|
| s1 | .6447 | .6089 | **.6048** | .6072 | .6122 | .6184 | .6343 | .6858 |
| s2 | .6401 | .6040 | **.6008** | .6040 | .6097 | .6169 | .6352 | .6995 |

- **Shape:** the minimum is at r = 3 for both seeds, the mode of the training distribution.
  - Inside the trained range, r = 6 costs +0.014 NLL. That is about the D8 → D4 gap: D4 s1 is 0.6188 on the same
    subset.
  - Beyond the trained range the loss degrades faster: r = 12 is +0.08 to +0.10.
- **Per-example oracle:** picking the best r in 1–6 per example would give 0.590 / 0.586 (−0.015 / −0.015).
  - So depth preference varies across examples. About 25% of examples do best at r ≥ 5.
  - This oracle is an optimistic upper bound (min over 6 noisy values). It is not evidence for halting, which stays
    unscheduled.

## 2. Greedy exact match by depth

**Deferred.** greedy_batch has no KV cache, so the CPU cost is prohibitive: about 1e15 FLOP at r = 12, and a 64-example
attempt exceeded 20 min. On the GPU after the C0 searches it costs an estimated < 0.1 GPU-h for 100 examples × 8 depths
× 2 seeds. That fits inside C0's remaining 36 GPU-h budget (projected use ≈ 34.4). I'll run it right after the last C0
search, before publishing the verdict, and report it here.

**Result (21 Dec 17:20, GPU, 400 dev examples, 2 seeds):**

| r | 1 | 2 | 3 | 4 | 6 | 8 | 12 |
|---|---|---|---|---|---|---|---|
| greedy EM (s1 / s2), % | 6.25 / 5.25 | 7.25 / 6.75 | 7.25 / 7.5 | 7.5 / 7.75 | 7.25 / 6.75 | 6.5 / 6.5 | 4.5 / 5.5 |
| outputs identical to r = 3 (s1 / s2) | .24 / .23 | .50 / .47 | 1 / 1 | .58 / .56 | .37 / .34 | .29 / .24 | .15 / .12 |

EM is flat from r = 2 to 6 and declines beyond. The outputs nevertheless change substantially with depth, so extra
iterations re-sample rather than refine.

## 3. Search cost at r = 3 vs r = 6

S3, 710 theorems, 120 s per-theorem clock. r = 2 is pending (it is the last C0 search).

| | solved | expansions / thm | Lean calls / thm | Lean error rate | clock-cut (all / unsolved) | wall s (solved) |
|---|---|---|---|---|---|---|
| s1 r3 | 129 | 22.0 | 158 | 0.879 | 0.58 / 0.71 | 26.1 |
| s1 r6 | 116 | 15.8 | 115 | 0.889 | 0.72 / 0.85 | 27.6 |
| s2 r3 | 136 | 21.9 | 157 | 0.880 | 0.56 / 0.69 | 23.8 |
| s2 r6 | 113 | 16.4 | 118 | 0.880 | 0.71 / 0.85 | 25.6 |

**Overhead:**
- r = 6 runs 14 vs 8 block applications per token (1.75× forward cost).
- In the same wall clock it gets **28% fewer expansions** and hits the clock on 85% of unsolved theorems (vs 70%).
- The Lean error rate per candidate is essentially unchanged.

**Matched budget** (theorems verified within k expansions; the "exp" field at solve time):

| k | 1 | 2 | 4 | 8 | 12 | 16 | 24 | full |
|---|---|---|---|---|---|---|---|---|
| s1 r3 / r6 | 32 / 33 | 59 / 50 | 78 / 72 | 93 / 91 | 98 / **102** | 107 / **110** | 123 / 114 | 129 / 116 |
| s2 r3 / r6 | 39 / 36 | 59 / 52 | 75 / 71 | 102 / 88 | 111 / 100 | 119 / 105 | 132 / 113 | 136 / 113 |
| mean Δ (r6 − r3) | −1 | −8 | −5 | −8 | −3.5 | −5.5 | −14 | −18 |

- **Attribution:** at matched expansions the deficit shrinks from −18 to about −4 to −8. Seed 1 shows no deficit at
  12–16 expansions; seed 2 keeps about −11 to −14.
- **Rough split:** about half to two-thirds of the full-budget deficit is search-time overhead (fewer expansions in the
  clock). The rest is a real, seed-dependent drop in model quality, consistent with the +0.014 NLL.
- **No budget where r = 6 is materially better** (s1 +3 to +4 at 12–16 expansions is within noise).
- **Caveat:** the matched-expansion comparison conditions on the search trajectory, so it is descriptive and not a
  controlled re-run.

## 4. Does extra depth help harder examples?

Strata are defined without R:
- **Theorem level:** number of human tactics; initial-goal length; empirical difficulty = how many of the 9 completed
  non-R S3 runs (D4, D8, G4) verify it.
- **Example level:** D4 seed-1 per-example NLL tercile; tactic length tercile.

**NLL, r6 − r3 (s1 / s2):**
- D4-NLL tercile: easy +.011 / +.013, mid +.013 / +.013, hard +.016 / +.021.
- Tactic length tercile: short +.010 / +.011, mid +.012 / +.013, long +.015 / +.018.
- **Extra depth hurts every stratum and hurts hard / long examples slightly more.** There is no crossover.

**Search, verified count r3 → r6:**

| stratum | n | s1 | s2 |
|---|---|---|---|
| 1 human tactic | 240 | 77 → 68 | 82 → 69 |
| 2–3 tactics | 227 | 47 → 44 | 49 → 41 |
| 4+ tactics | 243 | 5 → 4 | 5 → 3 |
| solved by 0 of 9 non-R runs | 513 | 0 → 3 | 2 → 0 |
| solved by 1–4 | 75 | 21 → 12 | 25 → 9 |
| solved by 5+ | 122 | 108 → 101 | 109 → 104 |

- **Losses:** concentrated in the mid-difficulty band (solved by 1–4 non-R runs). These are the budget-sensitive
  theorems, consistent with the overhead explanation.
- **Gains on the hardest theorems:** 3 vs 0 for s1 and 0 vs 2 for s2, i.e. noise.
- **Net per seed:** r6 gained 13 / 9 theorems vs r3 and lost 26 / 32. Gained and lost theorems do not differ
  consistently in difficulty.
- **Verdict on item 4:** no evidence that extra recurrence helps hard examples while hurting easy ones.

## 5. Representation dynamics across core iterations

Tactic positions, 2,000 examples; s2 is nearly identical to s1.

| t | 1 | 2 | 3 | 4 | 6 | 8 | 12 |
|---|---|---|---|---|---|---|---|
| ‖h_t − h_{t−1}‖ / ‖h_{t−1}‖ | 1.33 | 0.46 | 0.24 | 0.17 | 0.11 | 0.087 | 0.072 |
| ‖h_t − h_{t−2}‖ / ‖h_{t−1}‖ | — | 1.10 | 0.57 | 0.36 | 0.22 | 0.18 | 0.14 |
| ‖h_t‖ | 93 | 125 | 148 | 167 | 196 | 221 | 266 |

- **Not oscillation:** the 2-step change is about 2× the 1-step change, i.e. successive updates point the same way.
  An oscillation would make it ≪ 2×.
- **Not convergence:** the relative step levels off at about 7–8% per iteration instead of going to 0.
- **Drift:** the residual norm keeps growing almost linearly (about +11 to +12 per iteration from t ≈ 6 on), and the
  update direction is persistent.
- **Reading:** the core adds a roughly constant-direction increment each pass. There is no fixed point. The coda (and
  final LN) were trained on the norm / direction range of r ≤ 6 states, so beyond it the input distribution shifts
  steadily.
- This matches the continuous latent drift seen in v2-C.

## Interpretation: what explains the negative depth elasticity?

1. **Search-time overhead: the largest single factor.** At a fixed wall clock, r = 6 pays 1.75× per forward, loses
   28% of expansions and cuts more theorems.
2. **Training distribution and learned dynamics: a real but smaller quality loss.**
   - The model is tuned to the mode r = 3. In-range extra depth costs about one "D8 → D4" of NLL.
   - Out-of-range depth fails progressively, because the iteration is a drift, not a contraction toward a fixed
     point.
   - Nothing in training rewards stable states at r > 3 (no fixed-point, consistency or progressive-target objective).
3. **No hard-example benefit:** extra depth does not help harder examples in any independent stratum.

**Implications** (no architecture recommendation until the C0 verdict is published):
- **Gate (iii) failure:** it is mainly a statement about this training recipe plus the wall-clock search protocol,
  not proof that test-time depth cannot help.
- **Requirement for depth extrapolation:** a training signal that makes later iterations refine rather than drift.
  That is exactly the hypothesis the post-C0 denoising pilot tests, and items 1 and 5 provide its baseline measures
  (NLL vs r curve, step size, norm growth).
- **Expansion-matched protocol:** a fair test-time-depth claim needs a compute-matched search budget, i.e. a budget
  in expansions or FLOPs instead of a fixed clock. Any future depth evaluation should report both.
