# Programme D: CPU results (22 Dec 2026)

## 1. Correctness (`scripts/pd_tests.py`, `tests.json`): all pass

Families tested: R-LN, momentum (A; scalar and channel α), gated (B), learned order 2 (C) and input injection (I).

| Test | Result |
|---|---|
| Equivalence at initialization against R-LN, r = 1, 3, 8 | max \|Δ logits\| = **0** for A, B, C and I |
| Float64 gradcheck, including α, gate, mix, γ, core and LN_c parameters | passes for all 5 families |
| Causality: change tokens ≥ j, compare logits < j at r = 1, 3, 16 | max leak = **0** for all families |

Parameters at the 5M geometry (d 320, h 8, FFN 1280, V 437):

| Family | Params |
|---|---:|
| R-LN | 5,072,960 |
| A, scalar α | 5,072,961 |
| A, channel α | 5,073,280 |
| B | 5,073,921 |
| C | 5,278,080 |
| I | 5,073,280 |

## 2. Tiny synthetic training: negative and inconclusive (kept)

**Goal:** a cheap depth-extrapolation probe. Pointer chasing over 10 shuffled "x = y ;" statements; train at hops
1–4, evaluate at hops 1–8 and recurrent depths 1–16.
**Model:** d 64, 1 + 2 + 1 blocks, 1 thread per run.

| Run | Setup | Outcome |
|---|---|---|
| v1, seed 1, R-LN vs MOM, 4,000 steps | answer-only loss, single query | **both at chance** (accuracy 0.32–0.33 = 1/3 among the three digits present) at every hop count and depth. MOM's learned α → **−1.02**. |
| v2, seed 1, R-LN vs MOM | a query for every variable (dense supervision) | stopped at step 2,000 with both at the ln 3 plateau (loss 1.107 / 1.106). α → −0.78. |
| v2 probe, R-LN, lr 3e-3, 2,000 steps | | plateau (loss 1.108) |
| Sanity, R-LN, 4 statements, single hop, fixed r = 3, 1,200 steps | | plateau (1.11) |
| Sanity, copy the previous or first token, 400 steps | | learned (loss 0.01 and 0.017): the implementation trains |

**Reading:**
- At this size and step budget, the model does not learn the content-addressed lookup that multi-hop chasing
  needs. This is the familiar associative-recall plateau.
- The synthetic stage therefore gave **no evidence for or against** momentum's depth behaviour.
- **One consistent observation:** with no task signal to fit, MOM drove α strongly negative (−0.8 to −1.0) in
  both versions. That matches the damping direction predicted in specifications §1. But a negative α while the
  task is unlearned more likely reflects the dynamics of the untrained recurrence than a task-relevant mechanism.
  It is not evidence.

**What a useful synthetic probe needs** (recommended for D-1, not run, to stay within budget):
- a task with a learned extrapolation signal already in the project (the isolation C-ADD task, where carried LN
  gave depth extrapolation), with momentum added to that model;
- or a larger budget for pointer chasing (about 20k+ steps, d ≥ 128): roughly 10–20 CPU core-h, or a few GPU
  minutes.
