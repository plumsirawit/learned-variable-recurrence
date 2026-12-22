# Programme D: critical objections and recommended roadmap (draft, 22 Dec 2026)

## Objections to the proposal as written

**D1. The most likely fix for the observed failure is missing from the family list.**
- Stage 1 showed persistent rotation and no fixed point.
- Prior art (Bansal et al., 2022, "recall"; Geiping et al., 2025; Yang et al., 2024) attributes depth degradation
  in weight-shared recurrence mainly to the state forgetting the input, and fixes it by **re-injecting the input
  at every pass**.
- Our R-LN has no injection. Every family A–H should be compared against R-LN + injection (family I, zero-init
  gated, exactly R-LN at initialization). Otherwise a gain may be attributed to the wrong mechanism.

**D2. Momentum cannot create fixed points.**
- Families A and B leave the fixed-point set unchanged (the momentum term vanishes at a fixed point).
- If the 5M dynamics have no fixed point (stage 1), A can at most damp the drift.
- The pilot therefore tests "damping" (prediction: α < 0), not "convergence". Only C, E or I can change the
  attractor structure.

**D3. "Better at depth 16" is cheap to obtain and must be guarded.**
- A model that barely uses recurrence is depth-invariant by construction: it learns to make LN_c ∘ R nearly an
  identity on its state.
- Every claim needs the r = 3 guard (H-D2) and a **use of depth** check: performance at r = 1 vs r = 3 must still
  differ.
- Required metrics: D(r) relative to r = 3, NLL(3) and NLL(1) − NLL(3).

**D4. D (per-loop LoRA) is incompatible with depth extrapolation** as stated, because loop indices beyond training
have no adapters. Reformulate it as phase-conditioned or state-conditioned (E), or drop it for the extrapolation
question.

**D5. E and H carry causal-leakage risk.**
- Any g[t] pooled over the sequence leaks future tokens in teacher-forced training.
- Only per-position or causal-prefix pooling is acceptable. Our causality test (perturb future tokens, require
  zero change in past logits) must be part of every implementation's CI.

**D6. Scale and endpoint.**
- At 5M, R-LN tied dense models on verified search (Programme C references). NLL improvements at 5M did not
  translate into search (stage 1: R-LN had the best NLL and did not win search).
- An NLL-based gate is cheap but **diagnostic**. Any recurrence recommendation needs verified-search evidence at
  ordinary depth, as in Programme C.

**D7. Interaction with Programme C.**
- Programme D must not change the frozen R-LN reference. This implementation is separate (`pd_models.py`).
- A Programme D winner would enter Programme C only as a future arm, with its own preregistration.

**D8. Weight decay and initialization details matter.**
- With decay on α, α is pulled toward 0 (= R-LN). It must be excluded.
- Zero-initialized gates make every arm start at R-LN, which makes paired comparison meaningful. This is the
  design we use.

## Roadmap (proposal)

| Stage | Content | Resources | Gate |
|---|---|---|---|
| D-0 (22–24 Dec, CPU) | Specifications, tests, tiny synthetic pointer-chasing (R-LN vs MOM, plus INJ if budget allows), this report | ≤ 4 CPU core-h | G-D0 |
| D-1 (after approval) | 5M Lean pilot: RLN vs MOM (+ INJ), 2 seeds, dev NLL at depths 1–16 | about 4.3–6.5 GPU-h | G-D1 |
| D-2 | Verified search at r = 3 and 6 for D-1 checkpoints | about 6–7 GPU-h | G-D2 |
| D-3 | If A or I passes: family C (with a matched control) and causal E on the synthetic task, then the 5M pilot | CPU, then about 6 GPU-h | same gates |
| D-4 | Only with a 5M search gain: a 21M test inside Programme C's infrastructure, as a separately preregistered arm | Programme C-scale | director decision |
| Deferred | F (hierarchical), G (Gate II/III compositions), H (cross-token memory, halting) | — | after D-3 |

**Stop rule for the programme:** if A and I both fail G-D1 at 5M, report that depth-extrapolation fixes do not
transfer from synthetic tasks to Lean at this scale, and close Programme D's extrapolation line in favour of
Programme C's fixed-depth recurrence question.
