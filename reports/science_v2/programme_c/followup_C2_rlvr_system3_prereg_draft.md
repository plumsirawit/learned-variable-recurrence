# Follow-up C2: RLVR with four "System 3" arms (preregistration DRAFT)

**Status: DRAFT for Plum's review. Nothing runs from it.**
- **Requested by:** director notes `ff5fcc7b` (four System 3 arms) and `0e984c7b` (C2 on the critical path; Euler caps of 16 GPUs, 256 cores and 1,024 GB).
- **Gate:** C2 runs only if **C1 beats its control** (C1 prereg §4) **and** this draft is frozen as a preregistration. Freezing happens before any C2 search or training. Prover-Euler may build and unit-test the code beforehand (`0e984c7b` §2).
- **Starting point:** the C2 outline in §6 of `followup_C1_expert_iteration_prereg.md`. That outline asks for a GRPO-style update, a reward of 1 only for a verified proof of the original target, a KL penalty to the C1 student, and a control of C1 continued for matched updates, with the same pool rules and primary endpoint.
- **Open choices before freezing:** items marked **[fix at freeze]** are set from C1's measured Euler rates and outcomes **without** looking at any miniF2F result.

## 1. Question and framing

**Bessis's "System 3"** is the loop in which the verdicts of deliberate reasoning rewire intuition. Here the deliberate side is search with Lean as judge, plus loop depth r for the looped parents. The intuition is the policy's single forward pass. C1 is plain expert iteration: verified proofs become imitation targets. C2 asks two questions:

1. **Base:** does a verified-reward policy-gradient update (GRPO-style) improve on C1 continued, at matched updates and Lean calls?
2. **Mechanisms:** do four specific System 3 mechanisms each add to that base?
   - **D:** train on disagreement.
   - **H:** hindsight-lemma distillation.
   - **R:** depth distillation, with a matched counterpart for dense parents.
   - **V:** a calibrated System 1 value head used in the search priority.

**Scope.** All results are for 21–42M models in our harness, on miniF2F Valid, with Test at the end. They are not a claim about large provers.

## 2. Parents, pool and seeds

**Parents:** the 4 C1 **round-2 students**, i.e. D8-42M and R-LN-21M at training seeds 1 and 2. These are the checkpoints scored in C1's primary endpoint.
- **KL reference:** each parent's own C1 student, frozen.

**Pool:**
- **Source:** a fresh seeded sample (seed 20270101) from the 76,827 C1 candidates (training split at pin `0c200c9`, with C1 §2's exclusions).
- **Excluded:** the 512 C1 pool names (primaries and reserves).
- **Also excluded (added 2026-12-29):** the 2,000 item-D teacher-rewrite theorems (`reports/science_v2/programme_s/itemD_sample_record.md`, keys sha256 `a36623af…`). The C2 pool did not exist when item D was sampled, so item D could not exclude it. C2 excludes item D instead.
- **Size:** 512 primary targets plus 512 reserves, names only.
- **Construction:** C1 Amendment 2 (module-header normalization, reserves in rank order).
- **Use:** a rank prefix of size P, set by the cost-only rule in §7.
- **Holdout:** 10% of the pool targets, file-disjoint and seeded, are held out from training in every arm. They serve only the value-head calibration report (§5.4) and the λ selection.

**Never targets:** miniF2F, PutnamBench and the dev panel, as in C1.

**Seeds:**

| use | seeds |
| --- | --- |
| round-1 attempts | 201–208 |
| round-1 extra attempts | 209–210 |
| round-2 attempts | 211–218 |
| round-2 extra attempts | 219–220 |
| scoring | search seed 41 (frozen protocol) |

None of these seeds is 41 or 42 except scoring.

## 3. Shared data generation (identical in every arm unless stated)

**Searches.** Every search is S3 with k = 8, temperature 1, generation cap 192, 10 s / 1,800 s limits, and the frozen decoder and verifier.

**Lean-call cap.** Every attempt has a per-attempt cap of L_C2 Lean calls. L_C2 = the mean Lean calls of an 8-expansion C1 round-2 pool attempt, measured on Euler **[fix at freeze]**. This makes Lean calls equal by construction across arms, including the teacher searches in §4.3.

**Round structure (2 rounds).** Per target, per parent, each round has:
- **G = 8 group attempts** with the current policy;
- **2 extra attempts**, which feed the auxiliary slot (§4). In the base arm they are standard attempts, and their verified steps become expert-iteration pairs.

**Round 1 is shared.** All arms start from the same C1 student, so round-1 group attempts and standard extra attempts are generated once per parent and reused by every arm. The R arm's teacher extras (§4.3) and the V arm's head (trained on round-1 outcomes, used from round 2) are the only arm-specific round-1 items.

**Pool refresh in round 2.** The round-2 pool is the round-1 targets with mixed group reward (1–7 of 8 verified), capped at 3P/8 in rank order, plus P/8 fresh targets from the next ranks. It is the same target list in every arm of a parent.

**Reward.** 1 if the attempt returns a proof that passes the unchanged cold full-file verifier on the original target, else 0. There is no partial credit, and an unverified close scores 0.

## 4. Update rule and arms

### 4.0 Base B (GRPO for best-first search)

**Trajectory of an attempt:**
- a solved attempt: its verified proof path (root → closing tactic);
- a failed attempt: the path to the frontier node with the best priority when the attempt stopped.

**Advantage.** A_i = (R_i − mean R) / (std R + 1e-6) within the group of G = 8 attempts on a target. Groups with all-equal rewards have zero advantage and are skipped. Their count is reported.

**Policy loss.** A token-level clipped surrogate (PPO clip ε = 0.2) over the tactic tokens of each trajectory step, with the old policy being the round's data-generating policy. Added to it:
- β · KL(π ‖ π_ref), using the per-token k3 estimator, with **β = 0.04**;
- a CE imitation term on replay and auxiliary pairs, with weight 1.

**Batch per update:**
- 8 groups (GRPO);
- 48 replay pairs, the C1 replay stream with a fresh seeded order;
- **8 auxiliary CE slots** (filled per arm, below).

**Optimizer and schedule:**
- AdamW resumed from the C1 student's optimizer state, with the fit.py step code (bf16 autocast, clip 1.0, R-LN Poisson(2) depth as in C1);
- **lr 1e-5** constant after a 50-step linear warmup;
- **U = 400 updates per round**. Groups and auxiliary pairs cycle, and their repetition counts are reported.

**Auxiliary slots in B:** verified steps from the 2 standard extra attempts, i.e. plain expert-iteration pairs, de-duplicated.

### 4.1 Arm D: train on disagreement

**Disagreement score.** For every executed trajectory step (s, a), let ρ ∈ {1, …, 8} be a's rank by policy log-probability among the 8 candidates sampled at s.
- **Positive step** (on a verified proof): d = (ρ − 1)/7. A proof found along a tactic the policy ranked low scores high.
- **Negative step** (an executed tactic that errored, or whose subtree never closed): d = (8 − ρ)/7. A highly ranked tactic that failed scores high.

**Use:**
- each step's GRPO loss is weighted by w = 1 + d, so 1 ≤ w ≤ 2;
- groups enter the update stream with sampling probability ∝ 1 + mean d of the group, instead of uniformly.

**Distinct from the GRPO advantage.** The advantage comes from reward differences between attempts and ignores rank. d comes from the policy's own ranking against Lean's verdict on a single step, and it is defined on negative steps inside solved attempts too. The draft reports corr(d, |A|) per round. If it exceeds 0.8, the arm is flagged as "not distinct" in the report.

### 4.2 Arm H: hindsight-lemma distillation

**Extraction.** From every verified proof in the arm's own attempts, take each top-level step i ≥ 2 whose goal g_i needed a multi-step subproof (≥ 2 steps before the next top-level goal change). This is the Programme S stage-0 extraction, `stage0_measurements.md` §4.

**Pair:**
- input: the parent state s_j, the latest state before g_i with the same local context;
- target: `have h : T`, where T is g_i's target;
- require that `have h : T` (with T inside the 192-character cap) elaborates at s_j. This costs 1 Lean call each, and these calls are counted in the arm's Lean budget.
- **Triviality filter:** drop T if a single automation tactic from the frozen portfolio closes it.

**Use:** the arm's 8 auxiliary CE slots hold hindsight pairs instead of B's expert-iteration pairs.

**Report:**
- pairs per round;
- the share of the arm's scoring proofs that contain a stated `have`;
- the overlap of its T with stage-0 hindsight statistics, in aggregate only.

### 4.3 Arm R: depth distillation, with a matched dense counterpart

**Revision 1 (director, after Prover-Euler check-in 9).** The frozen Programme C model code accepts only 1 ≤ r ≤ 6, and R-LN is evaluated at r = 3. The primary teacher depth is therefore **r = 6**, inside the frozen code. A deeper teacher is a separate, flagged option (R-ext, below).

**Looped parents (R-LN-21M).** The 2 extra attempts run as teacher searches at test depth **r = 6**, the maximum of the trained support (Poisson(2), cap 6). That is about 2× the core forward FLOPs of the evaluation depth r = 3. Each has the same Lean-call cap L_C2, and the model code is unchanged.

From the teacher's verified proofs, keep the steps (s, a) where a is not in the depth-3 policy's top-8. Concretely, depth-3 log π(a|s) is below the 8th-best of the 8 candidates the depth-3 policy samples at s under the attempt's seed.

These steps fill the 8 auxiliary slots. The update is applied to the model at its training-depth distribution.

**Dense parents (D8-42M): the fair counterpart.** The 2 extra attempts run as teacher searches with **k = 16** candidates per expansion, about 2× the decode FLOPs per expansion. That matches the looped teacher's roughly 2× inference cost. They run under the same Lean-call cap L_C2, so a k = 16 search makes fewer expansions for the same Lean calls. The exact FLOP ratios of both teachers are measured with the profiler and reported.

Keep the verified steps that the k = 8 policy does not rank in its top 8, by the same rule.

**Prior risk (stated now).** r = 6 is inside the trained support but sampled in only about 5.3% of training steps: training depth is r = 1 + Poisson(2), capped at 6, with a mean of about 2.9 (`model.depth`). C0 showed that more loops than the training mode can hurt, so the teacher may find few or no extra verified steps.

**Option R-ext (flagged; not part of the primary design).** A teacher at r = 12 needs a model-code change, because the frozen code requires r ≤ 6. It runs only if Plum approves it at freezing, and only after this parity test:
- the changed code reproduces the frozen code's logits bit-for-bit (or to within bf16 tolerance, stated) at every r ∈ {1, …, 6} on fixed fixtures, for both looped parents;
- the r = 12 forward equals 12 explicit applications of the core block.

If approved, R-ext is an **additional secondary arm** with the same rules and a dense counterpart at k = 32 (about 4×). It is not in the Holm family, and P3 stays defined on the r = 6 teacher.
- **Rule:** if fewer than 50 teacher-only steps exist over both looped parents in round 1, the R arm is reported as **"no depth signal"**. It still runs, for the record.
- That outcome is itself evidence on the depth hypothesis and feeds the 42M depth-curriculum draft.

### 4.4 Arm V: calibrated System 1 value head

**Head.** A 2-layer MLP (width 256) on the trunk's final hidden state at the SEP position of the goal encoding. Its parameter count is reported, at under 0.5% of the trunk.

The input is **detached**: the head never changes the policy weights, so the V arm's policy update is identical to B's. The arm differs only through search priority.

**Target.** P(goal proved within budget), from search outcomes on non-holdout pool targets:
- label 1 for nodes on a verified proof path;
- label 0 for nodes expanded in attempts that ended without a proof;
- nodes off the proof path in solved attempts are excluded, as their status is unknown.

**Training.** Log loss (a proper scoring rule) on round-1 labels, then on round-1 plus round-2 labels, with a fixed 2,000 steps per round.

**Use in search.** priority = cumulative log π + λ · log V(s).
- **λ ∈ {0.5, 1, 2}** is chosen on the pool holdout by verified solves in round-1-trained form, before any miniF2F scoring.
- The same λ is then used in round-2 data generation and in scoring.

**Calibration report (holdout pool):**
- Brier score;
- ECE with 15 equal-width bins;
- a reliability curve;
- the same three for a frequency baseline (V = the base rate per depth).

The head's per-node inference FLOPs are reported against the trunk's.

### 4.5 Arm DHRV (combined)

All four mechanisms together:
- the D weighting;
- auxiliary slots split 4 hindsight + 4 teacher-distillation;
- the V priority.

### 4.6 Control C: C1 continued

**Procedure.** C1 expert-iteration rounds 3 and 4 from the same C1 student, on the same refreshed pool lists:
- 10 attempts per target, 8 + 2, under the same Lean-call cap;
- the adaptive filter (1–7 of 10);
- U = 400 updates per round, at batch 64 = 16 self pairs + 48 replay pairs, lr 1e-5 after a 50-step warmup.

**Matching.** Matched updates, attempts and Lean calls. It has no KL term and no GRPO.

## 5. Scoring and endpoints

### 5.1 Scoring

**Arms:** C, B, D, H, R, V and DHRV, i.e. 7 arms × 4 parents = **28 checkpoints**.

**Primary:** miniF2F **Valid**, search seed 41, frozen protocol, giving 6,832 searches.
- V and DHRV use their value-head priority.
- Every other harness component is unchanged.

**Test (at the end only):** after the Valid analysis is written and committed, all 28 checkpoints are scored on miniF2F Test at seed 41, another 6,832 searches.
- Test is confirmatory for hypotheses supported on Valid and descriptive for the rest.
- Valid and Test are never pooled.

### 5.2 Primary hypotheses (one family, Holm-corrected, α = 0.05 one-sided)

| hypothesis | comparison |
| --- | --- |
| P0 | B − C (RLVR beats C1 continued) |
| P1 | D − B |
| P2 | H − B |
| P3 | R − B |
| P4 | V − B |

**Test.** Each is an exact one-sided McNemar test on the pooled discordant counts over the 4 parents (4 × 244 paired items), run privately on Euler, with only b, c and the counts public.

**"Supported"** iff all hold:
- the Holm-adjusted p < 0.05;
- pooled Δ > 0;
- Δ > 0 in at least 3 of the 4 parents.

**Interpretation of P1–P4.** They are mechanism tests *given* the base. If P0 is not supported, P1–P4 are still reported, as additions to a base that did not beat C1 continued.

### 5.3 Secondary (descriptive, no correction)

1. DHRV − B, and DHRV − C.
2. The per-architecture split of every contrast (D8-42M versus R-LN-21M). For R, this is the looped teacher against the dense counterpart.
3. B − C1 student, i.e. against the parents' C1 scores from Euler.
4. In-pool solve rate by round and arm.
5. Informative group counts.
6. KL to the reference.
7. corr(d, |A|) (arm D).
8. Hindsight pair counts and stated-`have` share (arm H).
9. Teacher-only step counts (arm R).
10. Verification-failure rate in scoring.

### 5.4 Calibration endpoints (arm V, holdout pool)

- Brier score, ECE and the reliability curve, each against the frequency baseline.
- **Calibration "adequate"** iff ECE ≤ 0.05 and the Brier score beats the baseline.
- These are reported regardless of P4.

## 6. Stop rules

- **Insufficient signal:** if round 1 yields fewer than 200 informative groups (mixed reward) over the 4 parents, stop after round 1 and report.
- **Divergence:** stop that (arm, parent) and report if any of these happens:
  - non-finite loss;
  - mean token KL to the reference > 0.5 nats over 50 updates;
  - replay CE > 2× the C1 student's.
- **Caps (§7):** stop at a recorded boundary, i.e. after a complete round or a complete scoring cell set.

## 7. Compute (Euler, ≤ 16 GPUs, ≤ 256 cores, ≤ 1,024 GB at once, shared)

**Searches at pool size P:**

| item | searches |
| --- | ---: |
| round 1 (shared) | 4 × P × 10 |
| R-arm teacher extras, round 1 | 4 × P × 2 |
| round 2 (7 arms, refreshed pool of P/2 targets) | 7 × 4 × (P/2) × 10 |
| scoring, Valid + Test | 13,664 |

At P = 256 this is 10,240 + 2,048 + 35,840 + 13,664 ≈ **61,800 searches**.

**Rates [fix at freeze from C1's measured Euler rates]:**
- At the evaluation's miniF2F rates (≈ 0.107 searches/s per card, ≈ 64 CPU-s per search), 61,800 searches ≈ **160 GPU-h** and ≈ **1,100 CPU core-h**.
- Training is ≈ 7 × 4 × 2 × 400 = 22,400 updates plus value-head steps, ≈ 3–5 GPU-h.
- Pool searches on training-split targets were cheaper per search than miniF2F in B2, so these are upper estimates.

**Caps (draft):**
- **≤ 200 GPU-h and ≤ 1,500 CPU core-h in total;**
- per arm ≤ 30 GPU-h, excluding shared round 1 and scoring.

**Cost-only pool-size rule (never looks at outcomes).**
- After round 1's first 32 ranks × 10 attempts per parent, project the full design from the measured Euler rates.
- Then choose the largest P in {512, 384, 256, 192, 128} whose projection is ≤ 95% of both caps. The same P holds for all arms and parents.

**Expected wall time with 16 GPUs:** about 10–14 h of search plus scoring.

## 8. Implementation tests (Prover-Euler, before freezing; `0e984c7b` §2)

- **GRPO update:**
  - on a toy group, a hand-computed advantage gives the hand-computed gradient;
  - the KL estimator is checked against the exact KL on a small vocabulary.
- **Parity:** the replay CE path of the C2 step matches `pe_c1_finetune.py`'s step to within bf16 tolerance.
- **Disagreement:** rank computation on fixtures; w ∈ [1, 2].
- **Hindsight extraction:** reproduces the stage-0 candidate counts on a fixed 100-proof sample; elaboration check at s_j.
- **Depth teacher:** the r = 6 teacher runs through the frozen model code, and its r = 6 logits match the frozen `Policy` on fixtures. The k = 16 path decodes identically to k = 8 for the first 8 candidates under a fixed seed, or the divergence is documented. R-ext only: the parity test in §4.3.
- **Value head:**
  - detached, so the policy gradients are bit-identical with and without the head;
  - log-loss gradcheck in float64;
  - with λ = 0, the priority reproduces S3 exactly on fixtures.

## 9. Deviations and reporting

- Any change after freezing is an amendment recorded before the affected outcome.
- **Aggregates:** in `reports/prover_euler/STATUS.md`.
- **Analysis:** Science writes it in `reports/science_v2/programme_c/followup_C2_report.md`.
- **Citations to verify at freezing:**
  - GRPO (Shao et al., 2024, DeepSeekMath);
  - Bessis's System 3, as described in the director note;
  - the TypeSafe/Jev value-model reference named in `ff5fcc7b`.

  None is used as evidence here.

## 10. Candidate additions (director `188cee1c`; drafting only, decided after C1b reports)

Nothing here runs. Each item is written so it can be adopted or dropped at freezing. Each item that changes compute or Lean calls must keep §3's matching across arms.

### 10.1 Adaptive curriculum sampling (replaces or augments the round-2 pool refresh in §3)

**Signal.** In GRPO with a binary reward, a group's advantage is non-zero only when its rewards are mixed. The expected learning signal per target scales with p(1 − p), where p is the target's per-attempt verified rate under the current policy.

**Rule.** For target i with s_i verified attempts out of n_i so far (round 1, plus any earlier pool attempts of the same parent):
- p_i ~ Beta(a_i, b_i), with a_i = α₀ + s_i and b_i = β₀ + n_i − s_i;
- sampling weight **w_i = E[p(1 − p)] = a_i b_i / ((a_i + b_i)(a_i + b_i + 1))**.

This is the posterior expectation, not the plug-in p̂(1 − p̂). An untried target therefore keeps a positive weight.

**Prior.** α₀ = m·μ and β₀ = m·(1 − μ), with μ the parent's round-1 mean pool rate and m = 2 **[fix at freeze]**.

**Use.** The round-2 groups are drawn without replacement with probability ∝ w_i from the round-1 targets plus the next-rank fresh targets.
- The fresh targets' n_i = 0, so they get the prior weight.
- The draw is seeded and identical across arms of a parent, which keeps §3's "same target list in every arm".
- The fixed 3P/8 + P/8 split is replaced.

**To report.**
- The share of drawn groups that turn out mixed, against §3's rule replayed on the same round-1 data (offline, no extra Lean calls).
- The entropy of the target distribution.

**Literature.** Variance- or "learnability"-based prompt curricula for RL on LLMs. The exact references are verified at freezing, and none is used as evidence here.

### 10.2 Dr. GRPO normalisation fix (Liu et al., arXiv 2503.20783)

Two changes to §4.0:
1. **Advantage without std scaling:** A_i = R_i − mean R. With binary rewards, std R = √(p̂(1 − p̂)), so dividing by it up-weights nearly-all-0 or nearly-all-1 groups (Dr. GRPO's "question-level difficulty bias").
2. **No per-trajectory length normalisation.** The token-level surrogate is summed over tactic tokens and divided by a **constant**, G × L_max with L_max = 192, instead of by each trajectory's own token count. A trajectory's weight then does not depend on its length.

**Check at freezing:** a hand-computed toy group (§8) for both changes.

### 10.3 DAPO: clip-higher and dynamic sampling (Yu et al., arXiv 2503.14476)

1. **Clip-higher:** decoupled clip ranges, ε_low = 0.2 and ε_high = 0.28, where §4.0 has a symmetric 0.2. Low-probability tactic tokens can then gain probability, which counters entropy collapse.
   - **To report:** mean token entropy per update and the clipped-token share on each side.
2. **Dynamic sampling.** Groups with all-equal rewards are already skipped (§4.0). Under DAPO the batch is also **refilled**: further targets' groups are drawn (in the §10.1 order, if adopted) until each update has 8 mixed groups.
   - The extra attempts cost Lean calls. Matching (§3) is kept by charging them to every arm alike: the refill draws are generated once per parent and shared by all arms, as round 1 is.
   - The number of refill attempts is reported.
3. **Not adopted:** DAPO's overlong reward shaping, since tactics are capped at 192 by the decoder. Its token-level loss averaging is also not adopted, because 10.2's constant normaliser replaces it. The two papers' normalisers conflict, and only one may be frozen.

### 10.4 Proof simplification and hypothesis renaming/shuffling (remedy for C1's replay over-fitting)

**Motivation.** The C1 diagnosis (`followup_C1_diagnosis_report.md`) found that continued training on the already-fit replay stream over-fits it: unseen-data loss rises while in-sample loss falls (the memorization signature). Augmentation lowers repetition of identical strings without adding new sources.

1. **Proof simplification (NanoProof §3.3/§3.5, in spirit):** before a verified proof enters the replay or auxiliary stream, a Lean-checked greedy pass:
   - (a) drops each step in turn and keeps the drop if the proof still verifies;
   - (b) tries closing each remaining suffix with one tactic from a fixed list (`simp`, `omega`, `linarith`, `norm_num`, `decide`, `rfl`, `exact?` excluded) and keeps the first that verifies.

   Only cold-verifier-accepted results are used. **To report:** steps removed per proof and the Lean calls spent, which are charged to the arm's data generation.
2. **Hypothesis renaming:** for a training pair (goals, tactic), a seeded consistent renaming of local hypothesis names. It is applied to the context and to every token-boundary occurrence in the goal targets and the tactic, using fresh names from a fixed pool that clash with nothing in scope. Inaccessible (`✝`) names are left alone.
   - **Validity check:** a seeded 2% sample is replayed in the REPL. On the original state, Mathlib's `rename' h₁ => n₁, …` is run, then the renamed tactic. The check passes if the outcome status equals the original tactic's. The failure rate is reported, and renaming is dropped if more than 5% fail.
3. **Hypothesis shuffling:** a seeded permutation of the context lines that keeps dependency order. A hypothesis whose type mentions a name moves only after that name's line. No Lean check is needed, since the printed context order does not change the goal.
4. **Use:** each replay pair is shown in an augmented form with probability ½ (seeded), only in arms that adopt 10.4. The same augmentation stream is used across those arms.
   - **To report:** replay CE on unaugmented pairs (the memorization signature) and post-pin NLL, against the unaugmented control.
