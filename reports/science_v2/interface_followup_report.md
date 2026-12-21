# Interface follow-up: results and recommendation (2026-12-21 19:56 CET)

**References:**
- Preregistration: interface_followup_prereg.md (frozen in 576be61).
- Data: interface_followup_results.json (frozen analysis) and interface_followup_norms.json (post-hoc norm
  completion, see Deviations).
- Code: scripts/dn_followup.py, dn_followup_chain.sh, dn_followup_norms.py.
- The denoising pilot's verdict (mixed or negative, ceiling) is unchanged.

**Data:** dev only (C-ADD synthetic).

**Cost:**

| | GPU-h | CPU core-h |
|---|---|---|
| this follow-up | **0.78 of the 1.5 authorized** (one ticket, 19:07–19:54, 18 runs plus evaluation) | |
| pilot + follow-up | **1.35 of 6** | **0.83 of 48** |

No runs failed, no steps were non-finite, and nothing was retried.

## Result: every arm extrapolates exactly and stably; no interface or curriculum effect

**Primary stratum:** n = 16, paired carry / no-carry decoys with run length k ≥ 9 (364 items). This is beyond the
training run lengths (≤ 7) and needs 6–9 updates, so 4 cannot suffice. EM by update, mean of seeds 17–19:

| arm | 1 | 2 | 4 | 8 | 12 | 16 | 32 |
|---|---|---|---|---|---|---|---|
| S_A softmax, plain | 49.2 | 50.0 | 50.0 | **100** | 100 | 100 | **100** |
| S_D softmax, curriculum | 49.2 | 31.5 | 31.5 | 98.4 | 100 | 100 | 100 |
| L_A raw logits, plain | 49.2 | 50.0 | 50.0 | 100 | 100 | 100 | 100 |
| L_D raw logits, curriculum | 49.2 | 32.1 | 31.7 | 100 | 100 | 100 | 100 |
| N_A RMS-norm logits, plain | 49.2 | 50.0 | 50.0 | 100 | 100 | 100 | 100 |
| N_D RMS-norm logits, curriculum | 49.2 | 32.0 | 30.9 | 100 | 100 | 100 | 100 |

The 50% before the run is reached is the default "carry" guess: carry members are right and no-carry members wrong.
The curriculum arms make a less consistent default guess at 2–4 updates (about 31%). By 8 to 12 updates every arm is
exact.

**Preregistered decisions** (mean over seeds, ≥ 2 of 3 seeds positive):

| rule | contrast at 16 updates | result |
|---|---|---|
| H1 interface constraint matters (S_A − L_A ≥ 10) | **0.0** [0, 0] | **no** |
| H2a scale normalization recovers (N_A − L_A ≥ 10) | **0.0** | **no** |
| H2b simplex matters beyond scale (S_A − N_A ≥ 10) | **0.0** | **no** |
| H3 curriculum helps (D − A ≥ 5), per interface | **0.0** for S, L, N | **no** |
| H4 stable to 32 updates (EM32 − EM16 ≥ −2) | 0.0 in all arms | **yes, all arms** |

**Secondary results:**
- **Stability:** every item that is correct at its required update is still correct at 32, in all 6 arms.
- **Perturbation recovery** (one candidate slot set to a wrong digit after update 4): 99.8–100% by update 8, in all
  arms.
- **Seeds:** no seed variance in the primary stratum.
- **All sizes:** n = 20 reaches 100% by 16 updates in all arms (L: 99.9–100). n = 8 and 12 are exact.

## Memory-bypass check: three interfaces, three different routes

EM on the primary stratum at 16 updates, normal / candidate zeroed / memory reset (mean of seeds):

| arm | normal | candidate zeroed (memory only) | memory reset (candidate only) | channel used |
|---|---|---|---|---|
| S_A, S_D | 100 | **100**, 99.9 | 49.1 | **memory**; the softmax candidate is bypassed |
| L_A, L_D | 100 | 49.2 | **100** | **the logit candidate** |
| N_A | 100 | 49.6 | 49.2 | **both** (each alone fails) |
| N_D | 100 | 74.5 | 35.2 | both, unevenly |

**Consequences for the comparison:**
- **The S arms do not test the softmax interface at all.** The network routes the computation through the separate,
  LayerNormed memory.
- The L arms carry it through the candidate; N needs both.
- All three routes are exact and stable, so neither the candidate interface nor which channel carries the state
  decides depth extrapolation here.

## Representation norms: every arm converges to a fixed point

Means over 200 primary-panel items, seed 17 (post-hoc completion):

| arm | candidate norm, updates 1 → 8 → 32 | logit norm | memory norm |
|---|---|---|---|
| S | 0.9 → 1.0 → 1.0 | 23.4 → 24.2 → 24.2 | 20.1 → 21.2 → 21.2 |
| L | 21.0 → 21.1 → 21.1 | (same as candidate) | 17.8 → 18.7 → 18.7 |
| N | 3.2 → 3.2 → 3.2 | 23.6 → 24.0 → 24.0 | 18.8 → 20.8 → 20.8 |

All norms are constant from update 8 to 32. There is no drift, unlike C0's R, whose residual norm grows linearly
(r_depth_diagnostics.md).

## Key limitation found: "raw logits" are bounded by construction

The output head is logits = Wo · LN_o(x). Its LayerNorm caps the logit scale, so the L arm's carried candidate is
**not unbounded**. It self-stabilizes at a norm of about 21. The memory channel is LN_h(x) in every arm.

**Every carried channel in all six arms therefore passes through a normalization.** The follow-up compared three
normalized interfaces, and it did not test the condition that distinguishes C0's R: an **unnormalized residual
stream** carried between iterations. I should have caught this at design time. It limits what the null result can
say.

## Interpretation (what transfers, scoped)

1. **Not supported:** the candidate's form (simplex vs continuous vs RMS-normalized) or a denoising curriculum as the
   mechanism for stable depth extrapolation. On this task neither has any measurable effect, with three seeds,
   paired items and zero variance.
2. **Common to every arm that extrapolates here, and absent in C0's R:**
   - (a) **the carried state is normalized before it re-enters** (LN on memory; LN before the head for the
     candidate);
   - (b) **every iteration is supervised toward the same final answer.** C0's R is supervised only at its sampled
     final depth, through the coda;
   - (c) local updates and a small synthetic task.

   **(a) and (b) are now the leading hypotheses.** They are confounded with each other and with task and scale. This
   follow-up does not isolate them.
3. **Earlier conclusions to revise:**
   - The pilot report's "bounded, near-discrete interface" reading is **revised**. Boundedness via normalization
     plausibly matters; the simplex specifically does not.
   - The v2-C reading ("discrete interface needed") should likewise be read as "a normalized or fixed-point carried
     state". This is a hypothesis.

## Recommendation on a Lean investigation

**Not yet for the interface mechanism tested here.** It showed no effect, so there is nothing to transfer.

**What would deserve a Lean test, after one more synthetic isolation** (proposal only; needs review):
- **Design:** 2 × 2 × 3 seeds on the same decoy-corrected C-ADD:
  - carried-state normalization (memory = LN(x) vs the raw residual x, with no LN between iterations, as in C0's R);
  - × per-iteration answer supervision (loss at every update vs only at the final update).
- **Cost:** about 0.5 GPU-h, which fits the remaining 0.72 of the 1.5 authorized.
- **If either factor flips stable extrapolation into drift:** the Lean test is cheap and directly targeted. Retrain
  C0's R (5M, 2 seeds) with that single change (LN on the carried state between core iterations, and/or a coda
  readout loss at every iteration), then rerun the dev depth sweep r ∈ {2, 3, 6} with **expansion-matched** search
  budgets. That is about 5–6 GPU-h. It needs a new authorization. The test sets stay closed.
- **Scope:** none of this establishes performance on Lean or on large Transformers.

## Deviations

- **Norm logging.** The evaluation logged only memory norms: a string replacement intended to add candidate and logit
  norms did not match. The preregistered norm measurement was completed post hoc on existing checkpoints (seed 17,
  200 items, CPU; scripts/dn_followup_norms.py). The memory norms in interface_followup_results.json come from the
  full evaluation.
- **The L arm is not unbounded** (above). This is a design limitation, not a change after the fact.
