# Programme D: preregistration draft for the first 5M Lean pilot (DRAFT, not frozen; no GPU authorized)

**Status:** a proposal for director review. Programme D GPU authorization is currently zero. This document
requests it.

## 1. Question

At about 5M parameters (C0 R-LN geometry), does second-order momentum recurrence (family A) reduce R-LN's
degradation at recurrent depths beyond training, **without** losing performance at ordinary depth?

## 2. Arms (paired: same data order, same depth sequence, same initialization of shared weights)

| Arm | Definition | Params |
|---|---|---:|
| **RLN** | Science R-LN: d 320, h 8, FFN 1280, prelude 1, core 2, coda 1, carried LN after every pass, train r ~ 1 + Poisson(2) capped at 6 | 5,072,960 |
| **MOM** | RLN + α(H[t] − H[t−1]) inside LN_c; scalar α, α₀ = 0, no weight decay on α, H[−1] = H[0] | 5,072,961 |
| *(recommended third arm)* **INJ** | RLN with input injection: H[t+1] = LN_c(R(H[t] + γ ⊙ H[0])), γ ∈ R^d, γ₀ = 0, no decay on γ | 5,073,280 |

INJ is optional. With γ₀ = 0 it is exactly RLN at initialization. It is the prior-art control (literature §1); without
it, a positive MOM result cannot be attributed to momentum rather than to "any anchoring".

**Recipe (frozen, = C0 R-LN):**
- 30,000 steps, batch 64, lr 1e-3 (C0 R-LN's selected lr), warmup 1,000, cosine to 10%;
- AdamW (0.9, 0.95), decay 0.01 except α and γ, clip 1.0;
- BF16 autocast, goal cap 1,200;
- historical Science training data (B2 conventions, development only);
- training seeds 1 and 2 per arm. The depth sequence uses `random.Random(seed + 1000)`, shared across arms.

## 3. Endpoints

**Primary (depth robustness, dev NLL):**
- `D(r) = NLL_char(r) − NLL_char(3)` on the 2,000-example dev subsample (C0 convention), for r ∈ {1, 2, 3, 4, 6,
  8, 12, 16};
- primary summary: **mean of D(8), D(12) and D(16)**.

**Co-primary guard (ordinary depth):** NLL_char(3).

**Secondary (verified search, only if gate G-D1 passes):**
- seeded S3, k = 8, 32 expansions, dev panel 710;
- evaluated at r = 3 and r = 6, 2 search seeds per checkpoint;
- symbolic union and beyond-symbolic counts reported.

**Diagnostics:**
- per-pass rotation angle, relative step and pre-LN norm at r = 16 (stage-1 protocol);
- the learned α (or γ) and its sign;
- turning cosine cos∠(ΔH[t+1], ΔH[t]).

## 4. Hypotheses and predictions

- **H-D1:** MOM reduces the primary summary against RLN, in both seeds.
- **P-A1** (mechanism, from specifications §1): if H-D1 holds, the learned α < 0, and the per-pass rotation angle
  at r ≥ 8 is smaller than RLN's.
  - If H-D1 holds with α > 0, the mechanism claim (damping) is refuted, and the result needs another explanation.
- **H-D2:** MOM is non-inferior at r = 3: NLL_char(3) no more than 0.005 nats per character worse, in both seeds.

## 5. Decision gates

| Gate | Rule | Then |
|---|---|---|
| **G-D0** (preparation, CPU) | init equivalence, gradcheck and causality pass (**passed** 22 Dec); synthetic run done and reported (**done: inconclusive**, the task stayed on the recall plateau; cpu_results.md §2) | ask for GPU authorization |
| **G-D1** (go to search) | H-D2 holds **and** MOM's primary summary ≤ 0.5 × RLN's in **both** seeds (or INJ's, if run) | run the secondary search endpoint |
| **G-D1 futility** | MOM's summary ≥ RLN's in either seed, or the r = 3 guard fails | stop family A; report; move to C or E per the roadmap |
| **G-D2** (search) | at r = 6: MOM − RLN ≥ +5 verified solves (mean over 2 seeds × 2 search seeds) and lower 90% bound > 0; at r = 3: non-inferior at −5 | propose a replication seed and a larger-scale test |
| **Stability stop** | non-finite values, \|α\| > 1.5, clip rate > 95/100 post-warmup | stop the arm and report |

## 6. Cost (provisional, from C0 R-LN on swart's L40S)

| Item | GPU-h |
|---|---:|
| Training: 2 arms × 2 seeds (C0 R-LN about 1.0 GPU-h each at a 0.3 VRAM share, run concurrently) | about 4 |
| + INJ arm (2 seeds) | +2 |
| Dev NLL depth sweep, 8 depths × 4–6 checkpoints (2,000 examples each) | about 0.3 |
| Search (only if G-D1): 2 arms × 2 seeds × 2 depths × 2 search seeds at 32 expansions; r = 6 decode costs about 1.75× r = 3 | about 6–7 |
| **Total** | **about 4.3 without search, about 11 with search; +2 with INJ** |

CPU: about 2 core-h of verification per 8 searches, plus the symbolic control already done.

**Requested at this stage:** 6.5 GPU-h for training and the NLL sweep (with INJ). Search would be requested
separately after G-D1.
