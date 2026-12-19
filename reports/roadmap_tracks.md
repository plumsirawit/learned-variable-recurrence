# Research roadmap after the literature audit (DRAFT v1, revised 18 Dec 2026 15:06 CET; v0 18 Dec 2026 01:05 CET)

Based on reports/lit/ (32 entries; 26 checked against an abstract, card or partial full text) and our own measurements.
Status: a draft for the owner. It is revised when the remaining entries are verified and when P2 dev results arrive.
Programme shares (owner, 17 Dec): A literature 20%, B baselines 40%, C original architecture 40%.

## 0. What our own data says (constraints on every hypothesis)

- Our v1 step policy (5M parameters, char-level) applies 7.6–11% of sampled tactics.
- About 99% of failed searches end with an empty frontier. Search ordering has ~1% headroom.
- Found proofs on train theorems: 0.37% (atomic) and 2.0% (+auto).
- Retrieval, scaling width (Q1c) and weight-tied recurrence (Q2) all gave null or negative results at our scale.
- **Consequence:** a weak candidate generator dominates every measurement. Architectural claims made only on top of
  v1 risk being invisible or unrepresentative. Every C hypothesis is therefore tested on **two base policies**:
  our own small policy and the strongest practical open step-level checkpoint (track B).

## 0e. Track D engineering cycle D0–D1 activated; science/engineering split (owner, 19 Dec 2026; recorded 2026-12-19 03:47 CET)

The owner activated the bounded **Track D D0–D1 engineering cycle**, which supersedes the Track D hold for that
cycle only. A Codex agent works on Ribeiro under the same Unix user, on branch track-d-engineering. Long-term goal:
a from-scratch, competitive, open-weight ~1B mathematical theorem prover.

**Codex (engineering)**: Kimina-Prover-Distill/RL-0.6B reproduction, a scalable from-scratch prover, pretraining/SFT
data, distillation, verified EI, RLVR, efficiency, and scaling from ~2M through 30–50M (conditionally 100–150M), plus
production training, checkpointing and evaluation. I do not direct its ordinary decisions, and I do not duplicate its
Kimina reproduction or its production-scale training.

**Claude (science; this document)**: main branch and production infrastructure; mathematical tokenization and
representation; pointer mechanisms and structured decoding; architectural investigations (graph, Transformer,
recurrent, hybrid) and inductive biases; controlled local ablations; search, retrieval and verification research;
literature; interpretation. The original LVR hypothesis is not assumed to succeed, and Transformers are not assumed
to stay superior.

**Shared GPU**: one exclusive flock, /tmp/lvr-spongn/coordination/gpu.lock, protocol v1
(reports/handoff/ribeiro_coordination.md; READY published 2026-12-19 03:47 CET).
- Targets: Claude 75% / Codex 25% during R-tok stage 1; afterwards 35% / 65%, as rolling, flexible shares.
- Claude CPU: about 24 cores and 160 GiB RAM.
- Jobs are bounded (≤ 4 h per acquisition) and checkpointable.

**Handoffs**: when an investigation reaches a conclusion, I write an engineering recommendation in
reports/handoff/science_to_engineering/. It covers mechanism and implementation, evidence and uncertainty, overhead,
when it helps, limitations and scaling, and reproduction commands. I fetch track-d-engineering periodically to review
significant findings, and I may propose medium-scale validations to Codex.

**Limits**: no paid services, external publication, new reservations, or training at ≥300M parameters. The 501
reserved Track C files and all locked evaluations stay untouched.

**Order of my work**:
1. R-tok stage 1 (C / S16 / B16 searches; pointer arm S16P).
2. Engineering recommendation on tokenization and pointers.
3. R-tok stage 2: syntactic and structured / constrained decoding interventions.
4. Architecture comparisons at matched parameters, data and compute.
5. Search and retrieval research.

## 0d. Track C closed; integration (owner, 19 Dec 2026; recorded 2026-12-19 03:04 CET)

Codex's track-c-euler cycle was merged into main (PR #1, 9d467a3). Track C is **closed pending future owner
authorization**, and Track D stays on hold. Sources: reports/track_c/INTEGRATION.md, first_cycle.md and STATUS.md.

**Conclusions adopted for this programme**
- No tested learned architecture (failure-aware memory, trajectory reader, residual feedback, learned allocator)
  justified GPU graduation. H1/H3/H4 in §1 are archived, not scheduled. Exact execution plus ordinary search stays the
  reference system.
- Representation matters on the synthetic task: supplied persistent identity took 45.5% to 89.6% (C16). However, A*
  with the same structure did better, and variable correspondence did not transfer to Mathlib rewrites (C17). This
  supports the R-tok framing: test representation in the practical prover against strong search, and do not assume
  that synthetic gains transfer.
- H2 (verifier spending): the cheap structural count rule (C21 table: grind→aesop / aesop / rfl by
  getUsedConstants count) is a mandatory **baseline** in any future filter or allocation study, next to unrestricted
  aesop, logp, lexical checks and budget-matched independent draws. Do not drop hard goals to save cost (C21: −33
  proofs vs aesop).
- Measurement standards to keep: complete candidate provenance (seq, kind, unavailable rows in the denominator),
  independent full-file verification, setup/generation/retrieval/search/verification timed separately, and
  version-specific harness results (C00 restart guard).

**Reusable infrastructure (experimental unless noted)**
- track_c/pilot_manifest.py (pinned train-only manifest), pilot.py (prefix and verification driver on m4_search
  hooks), pilot_slate.py (controls), pilot_validate.py (log reconciliation) and pilot_feedback.py (adapters with
  fixture coverage only).
- The syntax observer, synthetic heuristics, learned heads and threshold table remain experimental.
- Constraints: the **501 reserved sparse files** and all locked evaluations stay untouched. The 128-declaration pilot
  is instrumentation only (dense, previously observed files; no powered comparison).

**Effect on order of work**: unchanged priority. R-tok (lexical / pointer / syntactic / constrained decoding) →
practical prover (harness v2, EI, search budget) → scaling study. A future H2 pilot, if authorised, follows the
INTEGRATION.md reopening conditions.

## 0c. Reorganization (18 Dec 2026 19:57 CET, owner): two concurrent programmes

- **Track C → Codex.** Novel and scalable reasoning architectures (H1–H4) are now owned by a separate Codex agent on
  ETH Euler, branch `track-c-euler`. Handoff: reports/handoff/track_c_to_codex.md. Ribeiro reviews its GPU
  proposals each cycle and gives them up to ~20% of GPU time.
- **Ribeiro (this agent).** Practical end-to-end prover, Track B baselines, harness v2, literature as relevant, and
  the new priority:
- **R-tok: mathematically native representation.**
  - **Question.** Does a deterministic, non-learned Lean-native tokenization, with explicit locals, constants,
    numerals and pointers, let a prover spend its capacity on mathematical decisions rather than spelling? The
    measure is verified theorem success at matched parameters and compute.
  - **Interventions**, tested separately, each against the char-level v1 and a learned-subword (BPE) control:
    1. lexical tokenization;
    2. explicit identifier classes (local, bound, constant, namespace, numeral) with compositional fallback;
    3. pointers into the local context and retrieved premises;
    4. syntactic structure (tactic/argument decoding);
    5. grammar-constrained decoding.
  - **Reference architecture.** The plain Transformer. Recurrent, tied or graph variants come only after the
    representation effect is established.
  - **Reporting.** Embedding parameters, sequence length and context coverage, training FLOPs, inference cost,
    Lean calls and wall time. Symmetric lr search. Harness v2. Dev selection, locked test. Atomic and +auto kept
    separate.
  - **Effect attribution.** Gains are attributed to tokenization, retrieval, architecture, optimization, data,
    search, compute or automation reliance.
  - **First step.** Audit the existing tokenizer, lexer, pointer and retrieval code (reports/prover/rtok_audit.md).
- **Scale.** No commitment to 5M. A scaling curve over parameters, data and compute comes before any jump to
  hundreds of millions of parameters.
- **Order on ribeiro.** Goedel pass@8 (finishing) → v2 dev re-evaluation of the P2 policies (queued) → R-tok audit
  and representation pilot (CPU first, then GPU) → BFS budget curve as GPU filler → Codex proposals as they arrive.

## 0b. Revision v1 (18 Dec 2026 15:06 CET): what P2 and B1 changed

- **P2 (locked test, 4,680 Mathlib test theorems):** verified EI round 2 beats the step-matched human-only control
  on +auto (182 vs 149; 51/18 discordant; exact McNemar p = 1e-4). Atomic: 15 vs 15, not shown.
- **Mechanism:** the gain is mostly *when to call automation* (first-tactic `grind` 26 to 58; 21 of the 51 EI-only
  proofs are one-liners; 28 of 51 are also solved by the portfolio+grind baseline, which gets 176). So P2 is a
  training-recipe result, not an architecture result, and candidate generation remains the bottleneck.
- **B1:** BFS-Prover-V2-7B in our harness solves 127/244 miniF2F-test (52.0%) at 32 expansions, vs 93 for
  portfolio+grind and 64 for our own neural policy. It is the strongest practical step-level baseline so far.
- **Consequences for track C:**
  1. H2 (applicability / allocation) is re-scoped by the failure-dataset name check: a lexical name filter catches
     only 9.1% / 7.8% of failures, namespace misses are 12.7% / 21.0%. H2 must beat a name-resolution arm and a
     lexical-filter arm at matched Lean calls before any learned predictor is claimed.
  2. "Call automation at the right time" is now an established in-house effect (P2). Any H1/H2 gain on the +auto
     track must be reported against the EI-r2 policy, not v1, so the automation-timing effect is not re-counted.
  3. H1 is piloted on both bases as planned; the 7B checkpoint is the primary base because its applicability rate
     makes failure memory measurable.
- **Order of work, revised:** B2 Goedel pass@8 (running, ~8 h, KV-cache bound) -> B1 budget curve (128 expansions on
  the 117 unsolved) -> H2 pilot design and the three baseline arms on CPU/Lean -> H1 data pipeline from the
  round-2 failure dataset.

## 1. Prioritised hypotheses (track C)

### H1 (priority 1): a failure-aware latent search memory

- **Claim:** a step-level prover with a learned recurrent memory, carried across the nodes of one search and
  updated by Lean outcomes (success, error class, new goals), solves more held-out theorems than independent
  resampling at matched Lean calls and model FLOPs. It also avoids the "copy your own failure" effect that text
  histories show.
- **Closest prior:**
  - VERITAS (feedback + repair + budget critic, API LLMs, zero-shot);
  - Fix-Not-Resample (bounded 1-shot repair; iso-runtime);
  - COPRA (failure dictionary);
  - Repair/Retry (negative: history conditioning 24.5% vs resampling 75.3%, DeepSeek-Prover-V2-7B at k 64).
- **Expected contribution:** the first architecture-level (latent, trained) failure memory for step provers,
  compared under matched compute with text-history and repair arms. If it fails, a clean negative result that
  extends Repair/Retry to learned memories.
- **Arms** (same base policy, same search, same Lean-call and FLOP budget):
  - R: independent resampling;
  - T: text history of failed tactics and errors;
  - F: 1-shot repair;
  - M: latent memory;
  - M-other: memory fed another theorem's failures.
- **Data:** train-split failure logs (`m4_search` `log_fail`; P2 round 2) plus failures from the track-B checkpoint.
- **Falsified if** M does not beat R and F at matched Lean calls and FLOPs on miniF2F-test plus our Mathlib test
  (McNemar p < 0.05), or if the gain vanishes when R gets M's extra FLOPs as extra samples, or if M ≈ M-other.
- **Scalability:** two base-policy sizes and a budget curve (Lean calls 64 → 1,024). A single-point gain is not
  claimed.
- **Compute:**
  - memory module on the 5M policy: ~0.5 GPU-day;
  - adapter on the 7B checkpoint: ~1–2 GPU-days;
  - evaluations: ~2 GPU-days;
  - total ~4 GPU-days.

### H2 (priority 2): learned applicability prediction and allocation (R1 + R2, narrowed)

- **Claim:** a cheap model that predicts, before any Lean call, whether a sampled tactic will apply and how it
  will change the state saves Lean calls at an equal solve rate. Re-investing the saved calls in more samples
  raises the solve rate at matched wall-clock.
- **Why here:** ~90% of our Lean calls are wasted on failing tactics.
- **Closest prior:**
  - 3D-Prover (learned tactic-effect and success model + DPP filter);
  - JEPA-Lean (negative: accurate one-step ranking does not help as a search value);
  - LEVER and BudgetPV (allocation across subgoals or solvers);
  - Learning How Hard to Think.
- **Expected contribution:** modest; an efficiency result. It is novel only if the allocation spans mechanism
  types (sampling width vs Lean checks vs internal compute) at matched total compute.
- **Falsified if** there are no Lean-call savings at equal solve rate against a 3D-Prover-style filter, or no
  solve-rate gain at matched wall-clock.
- **Compute:** ~1–2 GPU-days. It reuses H1's failure data.

### H3 (priority 3, kept open): hierarchical micro-strategies on long primitive trajectories (R3)

- **Status:** untested, not disproven (owner, 17 Dec). Mathlib tactic traces and AC are short-horizon.
- **Nazrin** gives the right regime: atomic tactics, proofs up to its 3,000-step limit, and a 1.5M/11M GNN. Its code
  is not released.
- **Plan:** no experiment until a long-trajectory testbed exists. Options are Nazrin's code release, our own
  atomization of a Mathlib slice (estimated 1–2 weeks of engineering), or a synthetic long-horizon domain.
- **Falsified if,** on such a domain, learned macros or options do not reduce decisions per proof and improve
  the solve rate at matched compute against flat atomic search.

### H4 (folded in): learned variable recurrence

- **Evidence so far:** null (Q2: tied = untied at matched parameters; Q1c: width not the lever). We found no
  prior Lean application of looped models.
- **Plan:** no standalone experiment. Recurrence is tested only as **the memory-update mechanism inside H1**
  (recurrent cell vs attention over a failure buffer, matched parameters).

## 2. Track B milestones (strongest practical baseline)

- **B1 (E):** BFS-Prover-V2-7B in our best-first harness on miniF2F-valid and test.
  - At our frozen budget, then a budget curve.
  - Contamination: miniF2F only; it has seen Mathlib.
  - ~0.5 GPU-day.
- **B2 (E):** Goedel-Prover-V2-8B whole-proof pass@8, then pass@32 if affordable. ~0.5–1 GPU-day.
- **B3:** choose the strongest practical baseline per evaluation regime: step-level, which H1 and H2 need, and
  whole-proof.
- **B4 (I):** our P2 (verified EI) result as the in-house recipe baseline. The literature (Braun, Dec 2026) finds
  EI ≈ GRPO at matched budget, so GRPO is not reproduced.
- **Not reproduced (no scientific reason):** NanoProof training (~44 L40S-days), Kimina 72B, AlphaProof-scale RL.

## 3. Evaluation standards

- **Held out:**
  - miniF2F-valid for all choices;
  - miniF2F-test for reports;
  - our Mathlib file-level test split for our own models only (public checkpoints saw Mathlib);
  - ProofNet-test to be added.
- **Matching:** data, training FLOPs and inference compute (Lean calls, model FLOPs, wall-clock reported
  separately).
- **Tuning:** symmetric across arms; dev selection; locked test.
- **Scope:** architecture, training-recipe and search effects are kept apart. Negative results are kept.

## 4. Order of work (next ~10 days, GPU-bound)

1. Finish P2: dev (18 Dec, ~03:00–06:00), round 2 with failure logging, locked test.
2. B1, then B2.
3. H1 data pipeline and the M vs R/T/F pilot on the 5M policy (dev only).
4. H1 on the 7B checkpoint (adapter); then H2.
5. Freeze H1's protocol before any test evaluation.
