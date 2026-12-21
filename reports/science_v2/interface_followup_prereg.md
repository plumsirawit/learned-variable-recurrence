# Interface follow-up: preregistration (frozen 2026-12-21 19:07 CET)

**Owner authorization:** 21 Dec 2026, after the denoising pilot (a5e069b). Up to **1.5 GPU-h** within the pilot's
original 6 GPU-h allowance, plus the existing 48 CPU core-h. Used so far: pilot 0.56 GPU-h; pilot + this
follow-up's smoke tests and panels 0.80 CPU core-h.

**The denoising pilot's verdict is unchanged:** mixed or negative (ceiling).

**Code:** scripts/dn_followup.py, which imports scripts/dn_pilot.py unchanged. **Configs:** configs/dn_followup.jsonl.
**Data:** dev only.

## Hypothesis

Does constraining the recurrent **candidate interface** improve stable depth extrapolation **independently of the
denoising curriculum**?

## Design: 3 × 2 factorial, 3 paired seeds (18 runs)

**Interface** (the only architectural difference; one shared network otherwise):

| interface | candidate fed back | property |
|---|---|---|
| **S** (softmax) | softmax(logits) | simplex, near-discrete; = the pilot's model |
| **L** (raw logits) | logits | unbounded, continuous |
| **N** (RMS-normalized logits) | logits / RMS(logits) | continuous and scale-normalized (norm √10), not a simplex |

N separates activation-scale stability (N ≈ S) from the simplex / near-discrete representation (S > N).

**Training** (exactly the pilot's arms):
- **A:** ordinary recurrent training; the auxiliary observation is pure noise.
- **D:** ordered denoising curriculum (0, 0.25, 0.5, 0.75), with 25% of rollouts fully blind.

**Kept identical across all 6 arms:**
- model: local Conv1d transition, J = 2, d = 416, 2.10M parameters;
- persistent memory h' = LN_h(x);
- per-update cross-entropy, 4 training updates;
- optimizer and recipe: AdamW 1e-3, 20k steps, bs 256;
- data order, initialization per seed, and noise streams.

Seeds 17, 18, 19 are paired across arms.

**Why 3 × 2, not the original 4-arm design:** the original "unbounded" arm also removed the memory LayerNorm. That
would have changed two things at once. Here memory is identical, and only the candidate interface varies.

## Decoy-corrected data

**Paired decoys** differ only at the deciding digit pair. Below a run of k pairs summing to 9, the deciding pair
either:
- generates a carry (sum ≥ 10), so the run's answer digits are 0; or
- does not (sum ≤ 8), so the run's digits are 9.

The smoke test verifies one differing pair and the expected run digits. Neither member can be solved locally.

**Training mixture:**
- 50% of draws are both members of a pair (n ≤ 8, k ∈ U{1..n−1}, so k ≤ 7);
- the rest are the pilot's mixture;
- all panel items are excluded.

**Panels** (new seed 2026122200 + n; sha256 935d142a…62e7):
- n ∈ {8, 12, 16, 20}: 400 pairs (800 items, k ∈ U{1..n−1}) plus 200 natural items each.

**Primary stratum: n = 16, paired items with k ≥ 9 (364 items).**
- This is genuinely extrapolative. The run length exceeds the training maximum (7).
- The deciding pair must travel more than 8 slots, beyond 4 updates × 2 slots.
- The required number of updates is ⌈(k+1)/2⌉ + 1, which is 6–9 here. Four updates cannot suffice.

## Evaluation (blind, as in the pilot)

- **Inputs:** a_k = 0; one fixed noise stream per item, paired across arms.
- **Reads:** one trajectory read at 1, 2, 4, 8, 12, 16, 32 updates.
- **Metrics:**
  - EM by size and stratum (carry / no-carry × k bin);
  - both members of a pair correct;
  - **stability:** the item is correct at its required update and still correct at 32, plus EM32 − EM16;
  - **norms** per update: memory, candidate, logits;
  - **perturbation:** one candidate slot set to a wrong digit after update 4, recovery by update 8. For L and N the
    slot's own scale is kept;
  - **memory-bypass check:** inference with (i) the candidate fed back as zeros (memory only) and (ii) memory reset
    every update (candidate only);
  - seed variability.

## Decision rules (exploratory; 3 seeds)

All on the primary stratum, EM at 16 updates, mean over seeds, with "≥ 2 of 3 seeds positive" required:

| rule | test | holds if |
|---|---|---|
| **H1** interface constraint matters | S_A − L_A | ≥ 10 pts |
| **H2a** scale normalization recovers it | N_A − L_A | ≥ 10 pts |
| **H2b** the simplex matters beyond scale | S_A − N_A | ≥ 10 pts |
| **H3** curriculum helps, per interface | D − A | ≥ 5 pts (and whether it rescues L) |
| **H4** stable to 32 updates | EM32 − EM16 | ≥ −2 pts, per arm |

- **Bypass flag:** memory-only inference (candidate zeroed) is within 5 pts of normal at 16 updates. That would mean
  the separate memory channel carries the computation, and the interface comparison is confounded. It will be
  reported as such.
- **Leakage or determinism failure:** the run is inconclusive.
- **Paired item bootstrap:** 90% intervals are reported for every contrast.

**Predictions** (recorded before running; not criteria):
- S_A extrapolates (from the pilot's decoy diagnostic);
- L_A degrades with depth and norm growth;
- N is uncertain;
- the curriculum adds little where S already works.

## Limitations (stated in advance)

- **Synthetic, local and aligned task:** unique answers, about 2M parameters. Nothing here establishes Lean or
  large-Transformer performance.
- **Memory is normalized in every arm.** C0's failure mode, an unbounded residual stream, is not reproduced. The
  bypass check shows whether the candidate is even the active channel.
- **N fixes the per-slot norm, not the direction.** It still differs from S in sign structure and sparsity.
- **One recipe and lr, no tuning.** An arm that is untrainable under this recipe will be reported as such, not
  rescued.

## Budget and order

- **Projected:** 18 runs (6 concurrent) plus evaluation ≈ **0.85 GPU-h**, from the pilot's measured 0.56 GPU-h for 12
  runs. Hard cap 1.5 GPU-h; cumulative pilot cap 6.
- **Order:** commit this file → train → evaluate → analyze → report.
- No broad sweeps, scaling or Lean.
