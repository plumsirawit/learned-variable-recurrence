# Science v2 · Phase A: retrospective audit of architectural and scaling conclusions

Drafted 2026-12-19 19:33 CET (Claude, science track) for the owner's programme "LVR-Prover Science v2: Joint Scaling and
Objective Alignment". Original reports and verdicts are unchanged and remain authoritative within their own scope.
This file only re-reads them against one question: **does the conclusion survive under joint scaling of parameters,
data, training compute and inference compute?**

## Classes

- **R (robust within scope):** pre-registered, ≥ 3 seeds or a large locked test, a clear margin, and no known
  confound for the stated claim. It still holds only at the tested scale.
- **Cd (conditional):** it holds, but depends on a design choice (task family, representation, budget regime) that
  scaling or a different objective could flip.
- **Cf (confounded):** a second factor co-varies with the factor named in the claim.
- **U (statistically unresolved):** the interval includes zero or the meaningful alternative, or the evidence is
  1–2 seeds or a single noisy search run.
- **Rep (requires replication):** a plausible, important result on one seed, panel or harness that the programme
  should re-test before relying on it.

A conclusion can carry two labels (e.g. Cd + U).

## Regime check (applies to every Mathlib result below)

| quantity | value | reading |
|---|---|---|
| human training pairs (Mathlib, ret_v0 pool) | 504,596 | goals + tactics; about 22M tactic target tokens at char level (43 per tactic) |
| typical run | 30k steps × bs 64 = 1.92M examples | **≈ 3.8 epochs**. This is repeated data, but within the ~4-epoch range where Muennighoff et al. (2023) find repetition nearly as good as unique data |
| model sizes tested | 2–11M (ours), 2.3–38M (Track D) | the Chinchilla-optimal token count for 5M is ~10⁸ tokens. Per-example tokens (goal ≤ 1200 chars + tactic) put us near that, so **not grossly data-starved at 5M; plausibly data-limited at ≥ 38M** (Track D E14: 38M gains < 1% NLL over 11M at matched data) |
| training compute per 5M run | ~2 GPU-h (our trainer), ~0.2 GPU-h (Track D fused trainer, at 11M) | optimisation regime: lr swept over 2–3 values per arm, cosine schedule, a single seed in most Mathlib runs |
| inference budget | k 8, 32 expansions, 120 s; **~3 of 32 expansions used** on unsolved theorems (S3 analysis) | the frozen search **stops early**, so the effective budget is ~10× smaller than the nominal one. Every "fixed-budget" Mathlib comparison is a *low-inference-budget* comparison |
| objective | next-token imitation NLL on one human tactic per state (single-positive) | mismatch: a theorem has many valid tactics, and NLL ranks policies only coarsely (Phase B analysis below) |

Consequence: our Mathlib architectural comparisons were run at **low effective inference budget, single-positive
imitation, ~4 epochs, 1 seed**. They are not data-starved at 5M, but they are objective- and inference-limited.
The synthetic comparisons (v2-A … v2-D, stage 1–2) had effectively unlimited fresh data, so data limits do not apply
to them. Task-family and representation choices do.

## Audit table

| # | programme / report | conclusion as recorded | class | why / what would change it |
|---|---|---|---|---|
| 1 | original LVR suite (v1; preregistration.md) | fixed and adaptive U/I/II/III variants near chance (4–7% macro dev), so the hypothesis was untestable | **Cd** | the tasks were unlearnable for every arm, including the teacher. That says nothing about architecture; it is a benchmark failure, already recorded as such |
| 2 | v2-A H2a | weight-tied loop + per-step traces extrapolates in depth on T1 (3/3 seeds, test); fails T4 | **R** (T1, ~2M, synthetic) / **Cd** | requires step supervision and a supplied depth. T4 failure = learnability. Says nothing about Lean |
| 3 | v2-A H2b, U_long | answer-only loops buy little; 2.5× updates do not close the gap | **R** within scope | compute control only on U; data unlimited |
| 4 | v2-B (exploratory) | discrete interface state removes drift; a local step trained on its local domain composes exactly | **Rep** (exploratory, 1–3 seeds) → partly replicated by v2-C | several ingredients changed at once (decoded state, count visibility, locality) — **Cf** for "drift is the only cause" (Track C assessment agrees) |
| 5 | v2-C H3a–c | discrete local rewrite loop (LR) exact at 2.5× length; locality matters (GR fails); beats AR scratchpad | **R** for C-ADD and mod-23 (3 seeds, prereg); **FAIL** mod-97 recorded | hand-coded tape, compaction, halting and band (disclosed). Architecture = local band + discrete state + traces. Transfer to Lean is an extrapolation |
| 6 | v2-C2 | 750× fewer traces suffice; verified self-training substitutes for traces at intermediate budgets; ST reinforces unfaithful procedures when weak | **R** (H4a/b); H4c **U** (inconclusive on p23) | data-budget result, directly relevant to Phase B (EI needs a competent start) |
| 7 | v2-D1 (pancake, CPU) | recurrence does not help decisions (H5a FAIL); extra test-time loops hurt; beam over a cheap policy ≫ internal iteration | **R** within task (3 seeds) / **Cd** | pancake's difficulty is error compounding, not per-decision compute, so a task where per-step reasoning depth binds could differ. Equal fresh data; small budget |
| 8 | v2-D2a (braid rewriting) | loop L6 ≈ stack S14 at 3.5× fewer params, matched block applications; small depth benefit (+3.7/+7.2, below the 5-point threshold); 2T hurts | **Cd** + partly **U** | the positive "parameter efficiency at matched compute" holds at 2M; whether it persists with scale is untested. The W head's +7.2 passes; P's +3.7 is below threshold |
| 9 | v2-D2b | verified EI: ~8× fewer demonstrations; full imitation still better on long proofs; k = 0 bootstrapping seed-dependent | **R** (prereg, 42 runs) | relevant to Phase B. Synthetic, step-verified, no shortcut contamination |
| 10 | v2-D2c | local communication gives size generalisation (99.8 vs 40.5 at n48); global RoPE best on depth; scaling the global model 2M→5M hurts size generalisation; MP recurrence = local stack at 6.5× compute; rounds = n breaks | **R** for locality/size (3 seeds) / **Cd** for "recurrence never helps" / H8e **U** (no gain from 2→5M) | favourable locality test (aligned pairs, fixed alphabet, local moves — Track C assessment). The "scaling hurts global models" point is one size pair |
| 11 | prover stage 1 (AC monoid, Lean-verified) | graph encoder (GR) generalises to larger terms; text transformer fails at n ≥ 8; GRloop (tied ×6) 1.6–1.8× over GR; untied GR14 better still | **R** for GR > TXT on size (same params) / **Cf** for "recurrence vs depth" (GR14 has 3.5× params; GRloop has 3.5× block applications vs GR) / **Cd** domain (ac_rfl closes it trivially) | the cleanest graph-vs-text evidence we have, but on a synthetic domain |
| 12 | stage 2 (curriculum EI) | EI extends competent policies beyond the supervised range; k = 64 bootstrapping 3/3; k = 0 partial | **R** (Lean-verified, 3 seeds) / **Cd** on a competent start | curriculum changes the data distribution (confound noted by Track C) |
| 13 | Q1 | GR-5M failure was optimisation, not architecture (verdict A) | **R** (3 seeds, dev + test) | correctly separates optimisation from architecture; a model for this programme |
| 14 | Q1c | tuned GR-2M ≥ tuned GR-5M (−1.9 at matched steps, −5.8 at matched FLOPs): negative scaling result | **U** + **Cd** | 3 seeds with per-seed spread ±15 points > effect. The 75k-step 2M arm was not re-tuned; a grid endpoint; **synthetic data was unlimited, so this is a capacity-not-needed result on an easy domain**, not evidence against scaling on Mathlib |
| 15 | Q2 (retriever) | weight-tied recurrent encoder ≈ untied at matched params (R@64 34.7 vs 35.6); multi-positive gain did not replicate on test | **R** for "no evidence that tying helps retrieval at 5M" / **U** for multi-positive (dev gain, test null) | retrieval only. Tying cost ~1.6× compute per step and was not matched on compute |
| 16 | Q3 | oracle premises small in proofs (+3/+5 of 4,680); pointer ≈ chars at 5M; bottleneck = choosing the step | **R** (locked test) for the 5M v1 harness / **Cd** | v1 harness (artifact: missing same-file decls) — absolute rates are lower bounds; the bottleneck claim should be re-checked under harness v2 |
| 17 | M4 v0/v1 | first verified Mathlib results; 5M policy ≈ portfolio+grind | **Cd** (harness v1 artifact) | a frozen locked test; comparisons inside it remain valid |
| 18 | P1 (headroom) | reordering cannot help: frontiers almost always empty | **R** for v1 search / **Cf** with search design | S3 shows the empty frontier is a *search design* effect (no re-expansion), not a fixed property; with re-expansion the budget is used and +52 proofs appear. P1's "parked" decision should be revisited |
| 19 | P2 (locked test) | +auto "EI helps" (182 vs 149, p = 0.0001); atomic "not shown" | **R** (locked, 4,680 theorems) / **Cd** | mechanism = learning when to call automation (grind); harness v1; v2 dev re-run consistent but underpowered (24/20) |
| 20 | R-tok stage 1–2 (today) | chars > seg16/BPE16; pointer repairs subword (59 → 70) but not chars (87.7 vs 83.3, n.s.); portfolio no gain | **R** for chars > subword at 5–11M, R = 3 (p ≤ 0.004) / **Cd** on scale | a subword vocabulary's disadvantage is copying context names; larger models may learn that. **Track D 38M still uses chars**, and the R-tok handoff already says re-check at 30M |
| 21 | S3 (concluded 19 Dec 23:06, R = 2) | re-expandable search 140 / 153 (mean 146.5) vs 87.7 (p < 5e-6) at 7.9× Lean calls; budget-matched mixed-policy runs ≥ 164; same-policy restarts ≈ 143 (extrapolated) | **Robust** for the per-run gain / **C** for the budget-matched ranking (one rho, extrapolated restart curve, wall-clock cap hit on 19%) | central to "inference compute" in this programme: **the inference-budget axis of every earlier fixed-budget comparison was ~10× under-used** |
| 22 | Track C (pilot; Codex) | feedback/failed-action conditioning infrastructure; C21 count rule as filter baseline; no proof gain established | **U** | closed by the owner; reusable infrastructure only |
| 23 | Track D E5 (Codex) | at ~matched 6ND, longer 2.3M beat 11M on calibration NLL; one greedy gain; neural reranking ≈ lexical | **U** (1 seed; 1 discordant pair) | NLL improved; proof coverage did not, an example of NLL/success decoupling |
| 24 | Track D E14 (Codex) | 38M vs 11M at matched data: NLL −0.85%, proofs 22/16 vs 24/25 (greedy + finisher); at matched 6ND 38M worse (11/4); 24k steps 28 vs 26; the alternative lr flips the seed-17 ranking | **U** + **Cd** | **greedy-only** evaluation (no search), 2 seeds, optimizer-sensitive, v2 pool (242k pairs) — **data-limited and inference-limited**. It cannot support "scale does not help" |
| 25 | Track D E9/E11/E13 (Codex) | larger pool → more 8-slot coverage; teacher/student demonstrations add few solves beyond human+symbolic | **Cd** | data-diversity effects visible only at multi-sample budgets. A supporting hint for objective/inference alignment |

## Cross-cutting findings

1. **Recurrence is not yet refuted. It was never tested in the regime where it is supposed to help.**
   - Every recurrent arm (v2-D1, D2a, D2c MP, stage-1 GRloop, Q2 B3tied) was compared at fixed training data, fixed
     inference procedure and ≤ 7M parameters, on tasks whose per-step difficulty did not bind (#7) or with
     continuous state (#2, #8).
   - Positive at fixed parameters: stage-1 GRloop 1.6–1.8× over GR; D2a L6 ≈ S14 at 3.5× fewer parameters.
     Negative at fixed compute against untied depth.
   - That is exactly the pattern the recent iso-depth scaling literature predicts (a recurrence is worth ~φ < 1 of a
     unique layer; see B_literature). It is neutral-to-negative on compute and positive on parameters.
   - **Whether recurrence changes the scaling *trajectory*** (the slope vs parameters, data or inference compute) has
     not been measured at all.
2. **The graph advantage is established on synthetic term domains only** (#10, #11). On Mathlib we have never
   trained a structure-aware state encoder: all Mathlib policies read pretty-printed goal text. A Nazrin-style
   native system (Expr graphs plus an atomic action space) is untested here and would change representation and
   action space together.
3. **Mathlib architecture and scale comparisons were inference-limited.** The frozen best-first search used ~3 of
   32 expansions (#21), and Track D evaluates greedy or ≤ 8 slots (#24, #25). Rankings at low budget need not hold at
   high budget (Phase B below shows rank flips between e ≤ 1 and e ≤ 32).
4. **Objective mismatch is measurable.** Across 8 searched policies, NLL rank vs verified rank has Spearman 0.79 at
   e ≤ 32 but only 0.57–0.62 at e ≤ 1–4. EI2 has *worse* human-dev NLL than C (0.631 vs 0.609) and the most proofs at
   every budget (Phase B pilot, `nll_vs_success.json`). NLL is a coarse filter (it separates tokenizations), not a
   selector among close policies.
5. **Seeds and search noise dominate small differences.** Single-run dev SD is ≈ 5 proofs; Q1c per-seed spread
   ±15 points. Several "negative" verdicts (#14, #24) are **U**, not evidence of absence.
6. **Data limits will bind at the scale of the goal.** The Mathlib human pool (~0.5M pairs, ~10⁸ tokens with
   goals) is far below the Chinchilla token count for even ~50M-parameter models (~10⁹). A 1B-parameter target needs
   formal pretraining, synthetic data, EI/RL, or repeated exposure beyond the ~4-epoch "free" zone. Architecture
   comparisons that ignore this axis will mis-rank families that differ in sample efficiency.

## What stays as is

All pre-registered verdicts above stand as recorded. This audit adds scope labels and does not re-score them. In
particular:
- P2's locked-test "EI helps (+auto)";
- R-tok's "chars stay default at 5–11M";
- v2-C's LR results;
- Q1's verdict A.

All remain in force within their scope.

## Update 2026-12-19 20:46 CET: Track D reply (track-d-engineering 77fce70)
- **#24 E14 is now optimizer-sensitive in the other direction.** At the alternate lr 3e-4, 38M solved 26 and 27 vs
  11M 22 and 19, the reverse of the original 1e-3 ranking on both seeds. Each 38M added 4 over the control union
  per seed. The class stays **U**: a scale comparison whose sign depends on one lr choice is unresolved by
  construction. It reinforces principle 3 of C_design (per-size lr grids, reported as sensitivity).
- Eight E14 checkpoints are available for read-only search on our share (Track D loader; 384-token goal window,
  543-symbol alphabet). This lets the inference-budget question be asked of their 11M/38M pair directly (B1).
- Panel overlap: the E14 and E9 residual panels share 56/57 theorems with our 710 (≈ 155 shared files). They are
  not independent of our dev panel and must not be pooled.
