# Programme C protocol and preregistration (DRAFT 1, 22 Dec 2026)

> **Historical draft.** For the January runs, see the [frozen January 2027 preregistration](../protocol_prereg_january_2027.md).

> **[24 December amendment](../../handoff/notes_from_director/2026-12-24_v01_and_prover.md).** A through C use the same frozen v0.1 formal Lean split, regardless of creator. Full A requires at least 350,000 distinct eligible pairs after reduction. Recompute the draft’s data, exposure and cost assumptions before protocol freeze.

> **Draft 2 (24 Dec, Science):** the v0.1 amendments (data, source mix, cross-source families, exposure, chronology, uncertainty) are in [protocol_draft2_v01.md](protocol_draft2_v01.md) and take precedence where they differ.

> **22 December owner amendment · [Programme C evaluation v2](../../handoff/notes_from_director/2026-12-22_programme_c_evaluation.md).** Historical Mathlib reservations and the fixed 710-problem endpoint below are superseded for Programme C. Recount the full eligible snapshot and assess a chronological panel before freeze. Keep miniF2F and PutnamBench quarantined.

**Status: DRAFT, not frozen.**
- It freezes after zahedi's calibration and the director's 24 Dec hardware decision.
- It must freeze before any principal architecture outcome is observed.
- Owner: Claude (science lead).
- Engineering counterpart: zahedi, consultation 4cfb748f.

Companion files in this folder:
- `arms.json` and `reference.json`: configurations, exact parameter counts and FLOPs.
- `fixtures/` and `scripts/pc_parity_test.py`: parity fixtures and their test.
- `corpus_measurements.json`: measurements of the historical corpus.
- `power.json` (from `scripts/pc_power.py`): variance components and power.
- `evaluation.md`: search semantics, prefix equivalence and cost.
- `objections.md`: critical review.

## 1. What this experiment tests

The experiment tests **normalized recurrent parameter sharing**: a fixed two-block core applied r = 3 times at
evaluation, with a shared carried-state LayerNorm and stochastic training depth.
- It compares this against dense stacks at matched unique parameters, matched width and matched executed depth.
- It does **not** test learned adaptive duration, depth extrapolation or test-time depth scaling. Those are archived
  (Lean stage 1: no fixed point, about 4° of rotation per iteration; r = 6 hurt C0's R by −18).
- The unnormalized R is not an arm. R-LN is the C0 R design plus one shared affine LayerNorm after every core pass,
  as in `train_tacgen.py` with `loop.ln = true`, unchanged.

## 2. Arms (exact, historical 433-symbol alphabet + 4 specials)

| Arm | d / h / FFN | Unique blocks | Block applications (eval) | Unique params | Train FLOP/position (T = 512, profiler) |
|---|---|---:|---:|---:|---:|
| D4-42M | 896 / 14 / 4032 | 4 | 4 | 42,188,160 | 278.5 M |
| D8-42M | 640 / 10 / 2816 | 8 | 8 | 42,292,608 | 290.0 M |
| R-LN-42M | 896 / 14 / 4032 | 4 (1 + 2 + 1) | 8 (r = 3) | 42,189,952 | 554.7 M at r = 3; 553.3 M expected over the training-depth law |
| G4-42M | 896 / 14 / 4032 | 4 | 4 | 42,188,160 | 278.5 M (dense SDPA with a mask; no sparsity savings) |
| R-LN-21M | 640 / 10 / 2816 | 4 (1 + 2 + 1) | 8 (r = 3) | 21,288,064 | 290.0 M at r = 3 |
| D8-84M | 896 / 14 / 4032 | 8 | 8 | 83,982,976 | 554.7 M |

All counts equal engineering's numbers exactly. They will change slightly with a re-fitted screened vocabulary
(embedding term (V + 4)·d).

**Training depth.** R-LN draws r ~ 1 + Poisson(2), capped at 6. E[r] = 2.978, so the expected number of block
applications is 7.96. Its depth stream is separate from the data order.

## 3. Hypotheses and contrasts

Let Δ(X − Y) be the mean over checkpoints of verified dev solves of X minus Y, on the 710-theorem panel at the
primary budget (§4).

| ID | Contrast | Matched | Not matched | Question | Role |
|---|---|---|---|---|---|
| H1 | R-LN-21M − D8-42M | block shapes (d 640), executed depth (8), training FLOPs within 0.03% at r = 3 | unique params (½), carried LN, stochastic depth | Does sharing two blocks across depth lose verified solving at half the parameters? | **primary, non-inferiority** |
| H2 | R-LN-42M − D8-84M | d 896, executed depth 8, FLOPs | params (½), LN, stochastic depth | Same as H1 at the larger width | secondary, non-inferiority |
| H3 | R-LN-42M − D4-42M | params (±0.004%), width | executed depth (8 vs 4), FLOPs (×1.99) | Does extra recurrent compute help at fixed parameters? | secondary, superiority |
| H4 | G4-42M − D4-42M | everything except the attention mask | wall-clock cost | Does the structure mask help at 42M? | secondary, superiority |
| H5 | D8-42M − D4-42M | params | width (640 vs 896), depth | Dense depth vs width at 42M | secondary, two-sided |
| H6 | [H2] − [H1] | | | Does the recurrent penalty or advantage change with scale (width 640 → 896, params ×2)? | exploratory, two-sided |
| — | R-LN-42M − D8-42M | params, executed depth | width, FLOPs (×1.91) | Equal-parameter comparison as engineering framed it | reported, not tested |

Confounds the design cannot remove (the report states them; §8 has the optional ablation):
1. **Carried-state LayerNorm.** R-LN has 3 extra normalizations per forward pass at r = 3; dense arms have none
   between blocks. Its effect on D8 is unknown. On synthetic tasks it was the active ingredient for depth
   extrapolation (isolation 2×2). At 5M, R-LN gained 0.013 nats per character over R.
2. **Stochastic depth** regularizes and changes the effective training computation (E = 7.96 vs 8 applications).
   It is confounded with sharing in H1–H3.
3. **Optimization.** Shared weights receive summed gradients from up to 6 applications. The same learning rate is
   not the same effective step. Mitigation: a symmetric lr pilot for every arm (§6); gradient-amplification
   monitoring.
4. **Weight sharing per se** is the target, but it cannot be separated from 1–3 in this design. Any H1/H2 claim is
   about *the R-LN recipe*, not about tying alone.
5. **Width differs** between H1 and H2. H6 confounds scale with width, as intended by the director's design.

## 4. Endpoints

**Primary:** verified solves out of 710 at **8 expansions** of seeded S3 search.
- Search settings: k = 8, reexpand 2.0, harness v2 prefix states, restart guard, tactic timeout 10 s, clock
  non-binding.
- Every reported proof is verified by an independent full-file `lake env lean` check, with no `sorry`, `admit` or
  `native_decide`.
- **Rationale for 8:** the director's choice, and the cheapest budget. Budget 8 has the smallest search noise in
  absolute solves (§5).

**Reported for every run** (all from one search run, see evaluation.md §2):
- anytime curve at 1, 2, 4, 8 expansions, plus 16 and 32 if the common decision raises the budget;
- union with the symbolic control (portfolio + grind: 80/710);
- beyond-symbolic solves and displaced proofs (symbolic-solvable, missed by the arm);
- Lean calls, generated characters, GPU-s and wall-s per theorem;
- clock-cut fraction (must be < 5%; it was 0/710 in B2 P0 at 600 s).

**Reference levels (D4-5M, B2 P0, seeded, 600 s clock):**
- budget 8: 93 and 97;
- budget 32: 131 and 131.
- Symbolic control alone: 80. At budget 8 the 5M policies are only about 15 above symbolic.

**Diagnostics only** (never used to select architectures): dev NLL per character, exact match, depth and norm
telemetry.

## 5. Variance, power and thresholds (from `power.json`)

Variance components were estimated from C0's 5M runs at budget 8.
- **Data used:** 5 arms × 2 training seeds × 2 search repeats, plus the seeded B2 D4 runs. 32-expansion values are
  in parentheses; they are inflated by C0's 120 s clock cuts.
- **Search seed SD** per run: **3.6** (5.1) solves.
- **Training seed SD** beyond search: **1.6** (≈ 0) solves. This is a weak estimate, about 5 degrees of freedom
  pooled over arms.
- **Theorem sampling SD** of an arm contrast (file-clustered bootstrap, 2,000 replicates): **3.8** (4.0) solves.

Standard error of a two-arm contrast at budget 8:

| Design per arm | Panel-conditional SE | + theorem sampling SE | Non-inferiority power at margin 5, true Δ = 0 (panel / population) | Superiority (+5 and lower bound > 0): power at true +8 / false-positive rate at true 0 |
|---|---:|---:|---|---|
| 2 training × 2 search seeds (engineering proposal) | 3.0 | 4.8 | 0.66 / 0.41 | 0.84 / 0.05 (panel) |
| 3 × 2 | 2.4 | 4.5 | 0.78 / 0.44 | 0.89 / 0.02 |
| **2 × 4** | **2.4** | 4.4 | **0.80** / 0.44 | 0.90 / 0.02 |
| 4 × 2 | 2.1 | 4.3 | 0.87 / 0.45 | 0.92 / 0.01 |

How to read the table:
- At 5M, **search noise dominates training-seed noise**, so extra search seeds buy nearly as much as extra training
  seeds.
- A search at 8 expansions costs about 30% of a search at 32. Training a 42M seed costs 2–5 GPU-h.
- **Recommendation:** 2 training seeds × **4 search seeds** per checkpoint. This costs about the same as the
  engineering plan's 2 × 2 searches at 16 expansions and almost matches a 4 × 2 design.
- The training-seed variance at 42M is unknown and may be larger. The protocol therefore re-estimates it from the
  12 principal runs, pooled over arms (6 df), and uses the larger of the 5M estimate and the 42M estimate.

**Review of the proposed thresholds** (margin −5 for non-inferiority; +5 with both seeds and a positive lower bound
for superiority):
1. **Margin 5 is defensible as a scientific margin.** That is 0.7% of the panel, 3.8% of the D4-5M budget-8
   level, and about one third of the 5M policy's beyond-symbolic margin at budget 8.
2. **With 2 × 2 the design is under-powered.** Even if R-LN-21M truly equals D8-42M, the one-sided 90% lower bound
   clears −5 only 66% of the time on the fixed panel, and 41% once theorem sampling is included. An "inconclusive"
   H1 is the *expected* outcome. The report must not present it as a negative.
3. **The interval must state its population.**
   - A file-clustered theorem bootstrap with seeds treated as fixed captures theorem sampling but not seed noise.
   - A seed-only interval captures seed noise but conditions on the panel.
   - **Proposal:** the primary interval is panel-conditional, with seeds random:
     `Δ ± t(df) · SE_panel`, with df from the pooled seed variance (Satterthwaite, ≥ 6 df by pooling arms).
     This answers "on these 710 dev theorems".
   - The population interval (two-stage bootstrap: files, then seeds within arm) is reported alongside. It is
     required for any claim beyond the panel.
4. **Superiority "+5 and both seeds positive and lower bound > 0"** is coherent. With 2 × 4 it has about 90%
   power at a true +8 and about 2% false positives. The "both seeds" clause adds little once the lower bound is
   required, but it is cheap protection against a single-seed fluke. Keep it.

**Multiplicity:**
- **H1 is the single primary hypothesis**, tested at one-sided α = 0.10 with no adjustment.
- **H2–H5:** Holm adjustment over the 4 confirmatory secondaries, at family-wise one-sided α = 0.10.
- H6 and the equal-parameter row are exploratory: estimates and intervals, no claims.
- Anytime budgets other than the primary are descriptive.

**Pre-declared interpretation:**

| Outcome for a non-inferiority contrast | Statement |
|---|---|
| lower bound > −5 | "R-LN at half the parameters is not worse than dense by more than 5/710 on this panel" |
| upper bound < −5 | "R-LN is worse by more than the margin" (negative) |
| interval straddles −5 | "inconclusive at this power". Report the estimate and the interval. The first remedy is the optional third training seed in all arms, not another architecture. |

For a superiority contrast, "not shown" is not "no effect". The report gives the interval and the smallest effect it
excludes.

Beyond-symbolic counts and compute-normalized views (solves per training PFLOP, per inference GPU-s) are mandatory
context for any recommendation. Recurrence is recommended for BPE transfer only if H1 or H2 is non-inferior
**and** the beyond-symbolic difference is non-inferior at the same margin.

## 6. Training recipe (frozen across arms)

**Data:** the formal-only reconstruction of the Science goal–tactic task (see `corpus.md`).
- Input: the last 1,200 goal characters, then SEP, then the tactic (≤ 192 characters), then EOS.
- Loss on tactic characters and EOS only.

**Optimizer:**
- AdamW (0.9, 0.95), weight decay 0.01, clip 1.0;
- 1,000 warmup steps, then cosine to 10% of peak;
- BF16 autocast with FP32 master weights and optimizer state;
- global batch 64 sequences.

**Normalization:** the token-sum over the whole global batch, as in the historical trainer and micro-batched when
needed (see objections O3).

**Schedule:** deterministic shuffled passes, with the endpoint frozen before results.
- **Primary endpoint: end of pass 4**, about 31.5k steps if the corpus is around 500k pairs. This matches C0's
  exposure of 3.8 with-replacement passes (30k steps × 64).
- Passes 1 and 2 are secondary, diagnostic checkpoints, with the same lr schedule (no re-warm). They are reported,
  never selected per arm.

**Learning rate:** 3e-4 and 6e-4 for every arm, symmetric pilots on held-out tuning data (not the 710 panel).
- Selection by tuning NLL. This is the one place NLL may select, and it selects within an arm, not between arms.
- If the best is at the grid edge for any arm, add one more point for **all** arms or record the edge.
- C0 found D8's best at 3e-3, the edge of its grid. At 42M, lower peaks are expected.

**Stability guards** (stop and report; never silently restart):
- non-finite loss or gradient;
- more than 95 clips per 100 post-warmup steps;
- for R-LN, the carried-state pre-LN norm growing more than 10× from its value at the end of warmup;
- shared-core gradient norm more than 10× the median of the dense arms at the same step.

## 7. Stopping and decision rules

- **Before principal runs:** parity (fixtures) and resume tests must pass. Any failure stops the campaign.
- **If an arm diverges** in both lr pilots: report it as unstable at this recipe and run no principal seeds for
  it. This is a result, not a reason to retune only that arm.
- **Cut order if resources fall short:** first the third seed, then D8-84M (H2, H6), then G4 (H4). H1 (R-LN-21M,
  D8-42M) and D4-42M are never cut.
- After the principal runs: analysis exactly as in §5. No architecture changes and no endpoint changes.

## 8. Optional ablation (proposal; needs approval)

**Arm D8-42M+LN:** D8-42M with a shared affine LayerNorm after blocks 3, 5 and 7 (the positions where R-LN-21M
normalizes at r = 3), trained at fixed depth.
- It turns H1 into a two-step decomposition: (D8+LN − D8) for normalization and (R-LN-21M − D8+LN) for sharing
  plus stochastic depth.
- **Cost:** one arm × 2 seeds, about 7 GPU-h plus searches.
- **Recommendation:** add it ahead of the optional third seed if the H1 point estimate lies in [−5, +5].

## 9. Freeze checklist

- [ ] Corpus rebuilt and counted (ribeiro / zahedi), screened vocabulary fixed, parameter counts recomputed.
- [ ] Calibration done (zahedi): positions per second per arm, memory at r = 6, decode cost per expansion.
- [ ] Budget fixed (8, or a common raise) and clock limit fixed from calibration. Budget raised only if every arm
      fits.
- [ ] Number of search seeds fixed (recommended 4).
- [ ] lr pilots done and selected per arm by the rule above.
- [ ] This document re-issued as FROZEN with a commit hash, before any principal search.
