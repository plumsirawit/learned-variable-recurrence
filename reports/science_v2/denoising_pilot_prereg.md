# Denoising-curriculum pilot: preregistration (frozen 2026-12-21 16:48 CET)

**Proposal:** reports/science_v2/post_c0_denoising_pilot.md (main 241ac99).
**Owner authorization:** 21 Dec 2026, after C0 completion. Hard cap of **6 GPU-h + 48 CPU core-h** on swart for the
whole pilot, including feasibility, profiling, failures and any replication. No unused C0 hours carry over.

**C0 closure (precondition met):**
- 4604a39: verdict, recommendations and conclusions pushed.
- d1bf9a9: c0_results.json from the preregistered analysis.
- Verdicts unchanged: R continue (via (i) only), G4 continue (via (i) only), R+V not built.
- The exploratory greedy-by-depth check was still running at freeze time; it is C0 accounting, not pilot accounting.

**Code:** scripts/dn_pilot.py at the commit that adds this file. Generator: lvr/bench_v2c.py (C-ADD), unchanged.
**Data:** dev only. No synthetic test sets (v2-C TEST_SEED unused), no Mathlib, no miniF2F, no Track C reserves, no
external data.

## Question

Can an ordered denoising curriculum teach a shared update to repair its own answer, so that extra updates improve
exact accuracy **with no solution information at inference**?

## Task and data

- **C-ADD:** n-digit addition, least significant digit (LSB) first, n + 1 answer slots. The slot count is inferred
  from the input.
- **Training:** n ~ U{1..8}. Carry chain forcing as in v2-C: chain ∈ {None, 1..n} uniformly.
  - Training draws exclude every scored panel item (exact (a, b) match).
  - Data order is fixed by the training seed and is identical across arms.
- **Scored dev panels:** n ∈ {8, 12, 16, 20}, 1,000 items each, new seed PANEL_SEED = 2026122100 + n. That is
  disjoint from v2-C dev (4242 + n) and v2-C test (20261214·100 + n).
  - Stratified by the reference longest carry chain L (reference carry steps), in bins {0–2, 3–5, 6–8, ≥ 9}, 250
    each.
  - Unfillable bins (≥ 9 at n = 8) are topped up with natural draws.
  - Panels are pinned in /tmp/lvr-spongn/runs_dn/panels.json; their sha256 is recorded at first creation.
- **Primary size: n = 16.**

## Model (one parameterization for every arm)

- **Per slot i:** problem code c_i = Ea[a_i] + Eb[b_i]; candidate z_i ∈ 10-simplex; memory h_i ∈ R^416; auxiliary
  observation q_i ∈ R^10.
- **Shared update:**
  - x = Wc c + Wz z + Wq q + h;
  - J = 2 applications of one weight-shared residual block [x += Conv1d_k3(GELU(LN x)); x += MLP_4×(LN x)];
  - logits = Wo LN_o(x), h' = LN_h(x), z' = softmax(logits).
- **No position embedding, loop index, timestep, halting head or reference trace.**
- **Size:** 2.10M parameters. d = 416.
- **Start state:** blank candidate (z = 0) and zero memory. Argmax decoding of the fixed one-hot code.

## Arms

| arm | training observation q_k = a_k·onehot(y) + √(1−a_k²)·ε | memory |
|---|---|---|
| A | a_k = 0 always (pure noise) | carried |
| B | D's levels, randomly permuted within each rollout | carried |
| C | D's ordered schedule | reset to 0 before every update (candidate still carried) |
| D | ordered a = (0, 0.25, 0.5, 0.75) | carried |

- **Rollouts:** 4 updates in training. Loss = mean over the 4 updates of the token cross-entropy on y. Full backprop
  through the rollout.
- **Blind rollouts:** in B–D, 25% of rollouts are fully blind (all a_k = 0).
  - The blind masks and permutations come from one control RNG that every arm consumes identically, so they are
    paired.
  - The noise ε comes from a per-seed generator.
- **Arm E** (discrete local rewrite with trace supervision): not trained. It is cited historically from v2-C (LR:
  100% EM at n = 16 and 20, all 3 seeds) as task context only, never as a paired estimate.

## Training recipe (shared; no arm-specific tuning or retries)

| setting | value |
|---|---|
| optimizer | AdamW, lr 1e-3, betas (0.9, 0.99), weight decay 0.01 |
| schedule | 500-step linear warmup, then cosine decay |
| batch | 256 |
| gradient clip | 1.0 |
| precision | fp32 with TF32 matmuls |
| steps | **S = 20,000**, fixed from profiling before scored runs (see Budget) |
| seeds | 17, 18, 19 (init, data and noise); same initialization across arms at a seed |
| checkpoint | final checkpoint only; no selection |

A 512-item n = 8 monitor (seed 777000, blind, 4 updates) is logged for diagnostics only. It never selects anything.

## Evaluation (blind)

- **Inference inputs:** a_k = 0 at every update, so q is pure Gaussian noise. One fixed noise stream per example
  (seeded by size and index), identical across arms. No gold prefix, corrupted reference, reference halting or
  target-derived mask. Arm C also resets memory at inference.
- **Reads:** one 16-update trajectory read at updates 1, 2, 4, 8, 16. No best-of selection.
- **Metrics:**
  - whole-answer EM and symbol accuracy, by size and by L bin;
  - wall time;
  - wrong→right and right→wrong counts from 4 to 8.
- **Perturbation (n = 16):**
  - after update 4, replace the candidate at one random slot with a wrong one-hot digit (memory untouched);
  - continue to update 8;
  - report EM against the unperturbed copy, and recovery given that the unperturbed copy is correct.
- **Compute control (n = 16):** 4 independent 4-update runs (independent noise streams), per-symbol plurality with
  ties broken to the smallest digit, against one 16-update trajectory (equal update count). Never selected by
  correctness.
- **Leakage check (n = 16):** answers are replaced before inference, and predictions must be bit-identical. A failure
  makes the run inconclusive.

## Decision rule (from the proposal; unchanged)

**Primary statistic:** D's paired change in n = 16 EM from 4 to 8 updates, averaged over seeds. Also reported:
- D − A, D − B and D − C at 8 updates;
- each arm's depth curve;
- whether D gains more from 4 to 8 than each control;
- per-seed values;
- paired item-level bootstrap intervals;
- the number of initially correct answers lost.

**Outcomes:**
- **Promising:** D gains ≥ 5 pts from 4 to 8 on average, **and** beats each of A, B and C by ≥ 3 pts on average at
  8, **and** each contrast is positive in ≥ 2 of 3 seeds. Three seeds support an exploratory decision only. If
  independent restarts win at equal cost, that limitation is stated before any recommendation.
- **Mixed or negative:** any threshold missed. The report then distinguishes:
  - a memory-only benefit;
  - denoising without an ordering advantage;
  - accuracy without depth gains;
  - floor or ceiling effects.

  It stops after reporting, with no rescue sweeps.
- **Inconclusive:** a feasibility, leakage, budget or reservation failure prevents a valid comparison.

**Optional replication** (C-EXPR mod 23, depth ≤ 3 → 6): only after a promising primary result and if the remaining
cap covers all of A–D × 3 seeds. Its details would be frozen in an amendment first.

## Material design choices and why (documented deviations or specifications of the proposal)

1. **Local, translation-equivariant transition (Conv1d k = 3 over answer slots; no positions).**
   - The proposal leaves the network unspecified, but it requires training on ≤ 8 digits and scoring at 16.
   - v2-C showed that global attention fails beyond the trained length (GR: 0% at n = 16) while local transitions
     extrapolate.
   - The paper's Maze model uses the same local, equivariant design.
   - Without locality the pilot would measure length generalization, not refinement.
2. **J = 2 inner block applications per update (shared weights).**
   - Information moves 2 slots per update, so 4 updates reach exactly the 8-digit training range. Items with a carry
     chain L ≥ 9 at n = 16 then **structurally need more than 4 updates**.
   - This makes "extra updates help" mechanistically testable by L stratum.
   - The paper uses J = 8 with long rollouts. With J = 8, 4 updates would already cover n = 16, and depth could not
     matter.
3. **Candidate fed back as softmax probabilities** (bounded, in the one-hot code space) rather than raw logits. This
   prevents unbounded growth of the candidate input, the failure mode of v2-C's I-cont. Memory has its own
   LayerNorm, as in the paper's dual readout.
4. **Fresh Gaussian noise at every evaluation update.** The paper finds frozen noise at inference collapses accuracy
   (37.9% vs 99.6% with fresh noise; Table 6). The proposal specifies independent noise, and this follows it.
5. **Kept from the proposal although it differs from the paper:**
   - The paper trains over K ~ U[20, 160] updates with truncated BPTT (4), feeds back its prediction re-noised, and
     uses MSE. The proposal's 4-update ordered schedule with a separate auxiliary channel is kept, because the
     primary question is extrapolation from 4 to 8 updates, the C0 failure mode.
   - Consequence: a negative result here does not refute the paper's long-rollout recipe. The report will say so.
6. **One-hot codec and argmax** as the proposal says. No learned autoencoder.

## Budget, stops and order

| phase | cap |
|---|---|
| feasibility | ≤ 0.25 GPU-h (smoke and profiling) |
| scoring reserve | ≥ 0.5 GPU-h |
| whole pilot | 6 GPU-h + 48 CPU core-h |

- **Order:**
  1. smoke checks: codec round trip, reference arithmetic, gradient flow, memory reset, tiny-batch overfit,
     deterministic noise stream;
  2. profile the throughput;
  3. **commit S and the projected cost** (12 runs + evaluation) before any scored run;
  4. train A–D × seeds 17, 18, 19 (paired);
  5. evaluate;
  6. analyze;
  7. report.
- **Stop rules:** stop if checks fail or the full primary comparison cannot fit the cap. Cumulative usage is logged
  and the next job is forecast before launch. The swart reservation end (22 Dec) overrides all estimates.
- **No:** learned codecs, Lean, scaling, C1, learned halting or further compute without review.

## Amendment 1: feasibility results and committed cost (before any scored run)

**Feasibility checks:**
- Smoke checks pass: codec round trip, reference arithmetic (C-ADD/C-EXPR self-check), gradient flow in all arms,
  memory reset in C only, deterministic noise stream, and tiny-batch overfit (arm D, 32 examples: blind EM 1.0 at 4
  and 8 updates).
- One **test-only** fix: the gradient-flow assertion now exempts arm C's memory LayerNorm (ln_h), which arm C never
  reads by design. Model and arm semantics are unchanged.
- The frozen decision-rule analysis (`analyze`) and the run chain (scripts/dn_chain.sh) were added. No change to the
  frozen design.

**Panels:** pinned, sha256 32efec4aac4882986db4191ff58a6059492d8ec5d4307ee7b73588b65101a9e5.
- n = 16: L bins 0–2 / 3–5 / 6–8 / ≥ 9, 250 each.
- n = 8: the ≥ 9 bin is unfillable and topped up with natural draws.

**Profile:** 25.0 ms per step at bs 256 on the L40S (shared with another user's job), i.e. 0.139 GPU-h per 20k-step
run.

**Committed cost:**

| item | GPU-h |
|---|---|
| S = 20,000 steps (unchanged) | |
| 12 runs, 4 concurrent in one gpucoord ticket | ≈ 1.7 (worst case: serial) |
| evaluation of 12 runs | ≈ 0.2 |
| feasibility already used | ≈ 0.05 |
| **total** | **≈ 2.0 of 6** |

CPU so far ≈ 0.5 of 48 core-h. This fits the cap with ≥ 0.5 GPU-h reserved for scoring.
