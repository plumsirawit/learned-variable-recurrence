# Research prioritization gate, test-exposure ledger and contribution assessment

Opened 2026-12-20 ~22:30 CET, after the owner's note on the first external (Gemini) audit. The audit's concern was
excessive small-scale experimentation of uncertain scientific or scaling relevance; we accept it as legitimate.
This file is standing policy for every proposal after C0. C0 itself continues unchanged under its preregistration
and the 36 GPU-h authorization.

## 1. The gate (required for every new proposal)

A proposal is not submitted for compute until it states all four items. If any item is weak, the proposal says so.

1. **Mechanism.** The general scientific mechanism under test, stated beyond the specific task or model.
2. **Scale relevance.** Why the result plausibly holds at larger parameter and data scales, and the concrete reasons
   it might *reverse* (e.g. effects that vanish with data, inductive biases that larger models learn anyway,
   regime-specific bottlenecks).
3. **Decision changed.** Which future research or engineering decision the outcome changes, for each possible
   result. If no outcome changes a decision, the experiment is not run.
4. **Cost and stopping.** GPU-h and CPU-h estimates, a hard cap, and a pre-specified stopping criterion (success,
   futility and budget).

Applied together with the existing rules:
- preregistration before results;
- symmetric tuning and matched compute;
- development data only;
- negative results kept;
- no expansion of compute authorizations without the owner.

## 2. Data closure and test-exposure ledger (for publication planning)

**Superseded 20 Dec ~23:00 by `exposure_register.md`** (cross-agent, reconciled with Track D). Two corrections to the table below: miniF2F Valid is *heavily* exposed (Track D D0 runs), and the Track C reserves are *not independent* of Science training (they are train-split files).

**Closed until a separately frozen final confirmation is approved:** miniF2F-test, the Mathlib locked test
(4,680 theorems) and the 501 Track C reserve files. All new work uses development data only (710 searchable dev
theorems, harness v2; synthetic dev splits).

**Previous exposure, to be disclosed in any publication:**

| split | when | what was evaluated | consequence |
|---|---|---|---|
| Mathlib locked test (4,680) | 16–18 Dec | M4 v0/v1 policies and the one-shot portfolio; portfolio + grind (176); Q1c GR-2M vs GR-5M (locked test, symmetric lr); P2 final (v1, C, EI-r2, atomic and +auto; EI-r2 182 vs C 149) | Opened several times by different studies. Each opening followed dev selection, but the split is no longer a pristine holdout for later studies on the same policy line. |
| miniF2F Test (244) | 16–18 Dec | v0/v1 neural search; portfolio + grind (93); BFS-Prover-V2-7B (127); Goedel-Prover-V2-8B pass@8 (152; union 163) | Baselines and our policies were reported on it. No training or tuning used it. |
| miniF2F Valid (244) | 16 Dec | portfolio + grind (91) only | Lightly exposed (symbolic baseline only). |
| synthetic LVR suites (v1/v2) | 11–15 Dec | locked IID/OOD tests behind `LVR_OPEN_TEST=1`, opened per preregistered study | Procedural holdouts; per-study disclosure in preregistration.md. |
| Track C reserves (501 files) | — | contents never opened | NOT independent: train-split files, inside all Science training (see exposure_register.md §2). |

Planning consequence: any confirmatory claim in a paper needs a fresh, date-separated Mathlib slice (the reserves do not qualify) (theorems added after our snapshot), frozen before use. The Mathlib locked test and
miniF2F-test results are reported as "previously exposed" wherever they appear.

## 3. Gate applied to the pending proposals

| proposal | mechanism | scale relevance and reversal risk | decision changed | cost and stopping | verdict |
|---|---|---|---|---|---|
| **C1** (joint scaling, 2/5/11M) | whether weight sharing changes the *slope* of verified success vs parameters, data and FLOPs | Slopes from 3 points at ≤ 11M are fragile. The iso-depth literature predicts recurrence is worth < 1 unique layer, so any advantage may shrink with scale. Reversal is likely if C0's NLL edge comes from regularization in a data-limited regime (D8 overfits after 25k), which more data removes. | Whether Track D trains a looped body at 38M+. | 80–190 GPU-h as designed; **too large for its decision value unless C0 shows a verified-success effect.** | **Re-scope after C0**: one decisive confirmation (see §5), not the full grid. |
| **B2** (objective arms) | whether the objective (multi-positive, EI, auxiliary heads, adaptive filter) beats continued imitation at a fixed body | Objective effects transfer to scale better than architecture effects: EI and distillation work at 7B–27B (Goedel-V3, DeepSeek-Prover). Reversal risk: small models may lack the competence for EI to bootstrap (v2-C2). | The Track D training recipe; directly useful. | ~6–10 GPU-h, stop at the first full budget curve. | **Keep**, after C0; strongest scale link of the pending items. |
| **H-comp** | see H_comp_assessment.md §6 | — | — | tier 1 2–4 GPU-h | **Not requested yet** (§6 there). |

## 4. A/B/C assessment after C0 (framework; filled in when c0_results.json lands)

The preregistered criteria (C_design §3) are preserved exactly. The three questions map onto them as follows.

| question | comparison | preregistered criterion used | evidence so far |
|---|---|---|---|
| **A. Parameter efficiency through weight sharing** | R (5.07M unique) vs D8 (10.0M), equal block applications, ≈ equal training FLOPs (0.99×) | gate (ii): Δ(R − D8) ≥ −3 proofs at full S3 budget | dev NLL: R 0.6028 vs D8 0.6048 (mean of 2 seeds). Verified success pending. |
| **B. Verified proof improvements at matched compute** | R vs D8 (matched training and inference FLOPs at r = 3); R vs D4 (matched parameters, R uses 2× FLOPs) | gate (i): Δ vs D4 ≥ 0 at some budget with upper bound > +5; the R − D8 delta with its interval is reported | pass@1: R 24.5 vs D8 26.5 vs D4 25.5 (within seed noise). S3 pending. |
| **C. Test-time depth and learned variable duration** | R at r ∈ {2, 3, 6} on the same checkpoints | gate (iii): r = 6 beats r̄ = 3 by > 3 proofs; R+V (learned halting) is built only if (iii) holds | pending (r = 6 is third in the search order; r = 2 last and may be cut by the budget guard) |

For each, the final report will give one recommendation: **advance**, **archive** or **one decisive confirmation
under a stronger regime**. The stronger regime would be: 11M, more unique data so the dense control is not
data-limited, 3 seeds, the same harness, and dev-only evaluation, with a fixed budget.

## 5. Strongest publishable contribution on existing hardware (draft; revised after C0)

Our hardware is one L40S on swart plus CPU, up to 22 Dec under the current reservation.

**Recommendation: a methodology and negative-results paper on evaluating small neural theorem provers**, with the
C0 architecture comparison as one case study. Rationale:
- **What is robust and general** (dev-split findings, several with preregistration and repeats):
  1. **Harness artifact.** Proof states from allTactics lack the file's own earlier declarations. This affected
     40–57% of Mathlib theorems; fixing it added +61 proofs (18 → 79 on dev) with no new false positives.
     This matters at any scale, because large-model harnesses use the same extraction.
  2. **Run-to-run noise floor.** An identical re-run differed by 8 proofs (92 vs 84; 19/27 discordant). Related
     policies differ on ~60 theorems. Unions of independent runs keep growing (182/710 after 13 runs). Single-run
     comparisons of a few proofs are not evidence.
  3. **Budget-matched search.** Re-expandable search gives +52 proofs at 7.9× Lean calls, but a budget-matched
     portfolio of independent runs wins (≥ 164). Search changes must be compared against budget-matched repeats.
  4. **NLL is a coarse proxy for verified success.** Spearman 0.57–0.79 by budget; EI has worse NLL and the most
     proofs.
  5. **Automation dominates small-model gains.** On miniF2F the "neural beats portfolio" result came entirely from
     grind proposals. EI mostly teaches when to call automation.
  6. **Negative scaling and architecture results at ≤ 11M** (Q1c: 2.5× width gives no gain with symmetric tuning;
     Q2: tying ≈ untied; C0 pending). These are reported as scoped negatives, not general claims.
- **Why this rather than an architecture paper.** An architecture claim at 5–10M parameters has low scale
  credibility, and the audit's concern applies most strongly there. Evaluation pitfalls (harness artifacts, variance,
  budget matching, proxy metrics) transfer directly to large-model prover evaluation, which reviewers value.
- **What it needs** before submission:
  - a frozen confirmation on unexposed data (Track C reserves or a date-separated Mathlib slice) for the headline
    numbers, under one pre-specified protocol;
  - disclosure of all previous test exposure (§2);
  - re-running the noise-floor and budget-matching analyses on one fixed harness.

  Mostly CPU plus ≤ 10 GPU-h. It would be scheduled only after approval, as a frozen confirmation.
- **Secondary option.** If C0 shows a clean verified-success effect, a short paper on "weight sharing at matched
  FLOPs for small Lean provers". This needs the decisive confirmation in §4 first, so it is not achievable on the
  current authorization.
