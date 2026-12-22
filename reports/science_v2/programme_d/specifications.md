# Programme D: architecture specifications, costs and critical assessment (draft, 22 Dec 2026)

**Implementation:** `scripts/pd_models.py`, standalone and independent of the Programme C reference.
**Tests:** `scripts/pd_tests.py`, results in `tests.json`.

## 0. Common frame

Depth recurrence over a causal pre-LN Transformer:

```
H[0] = P(emb(x))                                     (prelude, 1 block)
H[t+1] = Φ(H[t], H[t−1], …)                          (core R = 2 shared blocks inside Φ;  t = 0..r−1)
logits = head(LN_f(Q(H[r])))                         (coda, 1 block; tied head)
```

- t counts recurrent passes, not tokens.
- Every family below applies only **position-wise** operations to the state around the causal core, so causality is
  inherited.
- Checked empirically: perturbing tokens at positions ≥ j changes logits before j by **exactly 0** for every family
  at r = 1, 3 and 16 (`tests.json`).
- Training depth: r ~ 1 + Poisson(2), capped at 6. Evaluation depths: 1, 2, 3, 4, 6, 8, 12, 16.

**5M geometry:** d 320, h 8, FFN 1280, vocabulary 437 (C0 R-LN). Parameters and added cost per pass, from
`tests.json` and analysis:

| Family | Φ | Added params at 5M | Added FLOPs per position per pass | Exact R-LN at init? |
|---|---|---:|---:|---|
| R-LN (baseline) | LN_c(R(H[t])) | — (5,072,960 total) | — | — |
| A momentum, scalar α | LN_c(R(H[t]) + α(H[t] − H[t−1])), H[−1] = H[0], α₀ = 0 | **1** | 2d (negligible) | yes (max \|Δ\| = 0 at r = 1, 3, 8) |
| A, channel α | α ∈ R^d | 320 | 2d | yes |
| B gated | α_t = tanh(wᵀ LN_g(H[t]) + b) per position, w₀ = 0, b₀ = 0 | 961 | about 4d | yes |
| C learned order 2 | LN_c(R(W[H[t]; H[t−1]] + b)), W₀ = [I, 0] | 205,120 (+4.0%) | 4d², about +8% of a core pass | yes |
| C order p | W ∈ R^{d × pd} | (p·d + 1)·d | 2p·d² | yes, with W₀ = [I, 0, …] |
| D per-loop LoRA (rank ρ) | core weights W + A_t B_tᵀ for loop t | 2ρ·d·(n_mat) per loop. Bounded loops only. | small | yes, with B = 0 |
| E state-conditioned | W[t] = W₀ + U diag(g[t]) Vᵀ, g = MLP(pool(H[t])) | (2ρd + MLP) per matrix | O(ρd) plus g | yes, with g₀ = 0 |
| F hierarchical | S[t+1] = G(S[t], H[t]); ξ = Ψ(S); H[t+1] = F_ξ(H[t], H[t−1]) | design-dependent | design-dependent | depends |
| (control) I injection | LN_c(R(H[t] + H[0])) or a learned mix | 0 or d | d | **no**, unless gated with gate₀ = 0 |

## 1. Family A, momentum: what it can and cannot do

1. **Fixed points are unchanged.** At a fixed point H[t] = H[t−1] the momentum term vanishes, so
   {fixed points of A} = {fixed points of R-LN}. A can change only the *stability* and *speed* of convergence: the
   heavy-ball characteristic polynomial λ² − (μ + α)λ + α at a linearized eigenvalue μ.
   - **Stage 1 found no fixed point at 5M**, only steady rotation (about 4° per iteration) with stable norm. If no
     fixed point exists, A cannot create one.
   - At best it can damp the rotation (α < 0 averages toward the previous state) or slow the drift.
   - **Falsifiable prediction P-A1:** if A improves extrapolation, the learned α is **negative**, and the per-pass
     rotation angle at depth > 6 is smaller than R-LN's.
2. **Sign.** With persistent rotation, α > 0 adds the previous step in the same direction, which accelerates drift.
   Expect α > 0 to *hurt* extrapolation unless the dynamics converge.
3. **Scale mismatch at t = 1.** H[0] is the prelude output (not normalized) while H[1] is normalized. The first
   difference H[1] − H[0] therefore mixes scales.
   - Option `ln0`: H[0] = LN_c(P(emb)). It is tested on the synthetic task, but it is **not** in the baseline,
     because it would change R-LN.
4. **Weight decay:** α must be excluded from weight decay. Otherwise decay biases it toward 0, which equals R-LN.
5. **Parameter matching:** scalar A adds 1 parameter, so it is effectively matched. Channel A adds 0.006%.

## 2. Families B and C

- **B** can switch momentum on and off per position and per pass. It still cannot create fixed points (same
  argument as A, since the gated term also vanishes when H[t] = H[t−1]).
- **C** changes the map itself: W[H; H] + b at H[t] = H[t−1] is (W₁ + W₂)H + b. So C **can** create or move fixed
  points.
  - It adds 4% parameters. A parameter-matched control is needed: R-LN with the FFN widened by 205k parameters, or
    an identity-initialized single-input mix W′H + b′ with the same rank.
  - C with order p generalizes linear multistep methods (LM-ResNet).

## 3. Families D–H: assessment and recommended order

| Family | Assessment | Recommendation |
|---|---|---|
| D per-loop LoRA | Prior art (relaxed recursive transformers). Ties adapters to the loop index, so it **cannot run beyond the trained number of loops** without a rule for t > T_train. | Reformulate: loop-*phase*-conditioned (e.g. sin/cos of t) or E-style state conditioning. Low priority for extrapolation. |
| E state-conditioned | Principled: the operator depends on where the state is, not on the step count, so it can extrapolate. Risk: g pooled over positions leaks future tokens. | Only causal per-position g, or prefix-pooled (cumulative mean). Test leakage as in `pd_tests.py`. Medium priority. |
| F hierarchical | Two timescales (HRM-like). Large design space and expensive to tune; reported gains are on puzzles, not on language-model proving. | Defer until A, I and E are resolved. Keep a small synthetic probe only. |
| G compositions (LVR Gate II/III) | Earlier project work on hierarchical recurrent compositions. | Revisit after Programme C reports; no new work now. |
| H latent memory across tokens and variable duration | Breaks parallel teacher-forced training; leakage risk is high; halting is a separate hypothesis (Programme C keeps it out). | Defer. If pursued, start with per-token halting on a fixed-depth trained model (no training change). |

**Proposed priority:**
1. **Input injection (I)**: the control the literature says matters most, at zero added parameters.
2. **A**: as directed; cheap; clear predictions P-A1.
3. **C**, with a parameter-matched control.
4. **E**, causal.
5. D, F, G, H deferred.

## 4. Confounders and checks required in every comparison

1. **Depth gains bought by worse ordinary-depth performance.** Always report r = 3 (the trained typical depth)
   next to the extrapolation depths. A family "extrapolates better" only if its r = 3 metric is non-inferior
   *and* its degradation from r = 3 to r = 8 or 16 is smaller.
2. **Initialization equivalence.** Every family starts exactly at R-LN (verified). Any difference is learned, not
   an initialization artifact.
3. **Parameter and FLOP matching.** A and B are matched. C needs a matched control. I is matched.
4. **Optimization.** Same lr, schedule, data order and depth sequence for every arm (paired). α and gate
   parameters get no weight decay. lr sensitivity checked symmetrically.
5. **Causal leakage.** Checked for A–C and I (position-wise). E and H need explicit tests.
6. **Normalization.** The LN_c placement is unchanged across arms. `ln0` is varied only as a declared factor.
7. **Truncated or full backpropagation.** Full backpropagation through all passes for every arm (as in C0). It is
   not changed between arms.
