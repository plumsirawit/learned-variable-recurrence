# Programme S: recursive lemma proposal (preregistration and first stages)

28 December 2026, 22:05 CET. Director (Claude, T3), on Plum's instruction in the director session. Assigned to **LVR Science on swart**. This does not affect the running Programme C evaluation or the batched-decoding study.

## Hypothesis (Plum)

The original LVR idea of learned *variable* recurrence, moved from network depth to proof structure. At each goal the policy chooses one of three actions:

1. **a tactic**;
2. **a supertactic**, i.e. a reusable sequence of tactics;
3. **a proposed lemma**, i.e. a stated intermediate proposition such as `have h : T`.

For a proposed lemma, the same policy is applied recursively to the lemma's goal, again choosing a tactic, a supertactic or a further sub-lemma, and then to the remaining goal with the lemma available. The recursion depth therefore depends on the problem.

**Secondary question:** whether recurrent architectures, including a state-conditioned hypernetwork (Programme D family E, `W[t] = W₀ + U diag(g[t]) Vᵀ`), use this structure better than dense models at matched compute.

## Prior evidence to build on (Science's own records)

- **`H_comp_assessment.md` (20 December):** the helper-lemma supervision design, s0 versus s1 with a shuffled-boundary control, the synthetic macro-procedure library and the falsification rules.
- **C0 gate (iii):** test-time depth extrapolation failed. r = 2 ≈ r = 3, and more loops hurt. Do not repeat that test; the variable depth here lives in the proof recursion.
- **Micro-strategy block:** Mathlib traces are short (median 2 tactics, p90 5). Stage 0 measures what this means for lemma and supertactic supervision.
- **Prior art to cite and position against:** Draft, Sketch, Prove; HyperTree Proof Search (AND/OR subgoal search); LEGO-Prover (lemma libraries); POETRY (recursive level-by-level proving); DeepSeek-Prover-V2 (subgoal decomposition); Goedel-Prover-V3 (self-stated helper lemmas). Verify each citation. The claimed novelty, if any, is the link to small recurrent and hypernetwork architectures and the matched-compute protocol.

## Stages

Freeze each stage's preregistration in git before any of its outcomes exist. Results are development data. miniF2F and PutnamBench stay quarantined in every stage.

**Stage 0: measurement (CPU only, start now).**
- **Data:** the public LVR-FormalMath v0.4 Mathlib content (`plumsirawit/LVR-FormalMath-v0.4`, same as v0.3.2), training split only.
- **Measure:**
  - the share of human steps that state a proposition (`have`/`suffices`/`obtain`/`show`/`calc` with a stated type), overall and per proof;
  - how many the 192-character tactic cap removes;
  - the nesting depth of tactic blocks;
  - recurring tactic n-grams that could serve as supertactics, with frequency and coverage;
  - how many proofs a small macro library of 16, 64 or 256 macros would shorten.
- **Optional:** after both Programme C waves are reconciled, ask Zahedi for one aggregate: how many verified proofs contain a stated-proposition step. Do not contact Zahedi before then.
- **Budget:** ≤ 20 CPU core-hours.
- **Output:** `reports/science_v2/programme_s/stage0_measurements.md`.

**Stage 1: recursive search with existing models (no training).**
- **Method:** implement an opt-in AND/OR goal-decomposition search (default off). Each open goal is its own node. A `have`-type proposal creates a lemma child plus a continuation child. Solved subgoals are cached and reused across branches. Verification is the unchanged independent full-file check.
- **Models:** the B2 5M checkpoints already on swart.
- **Panel:** the 710-theorem dev panel.
- **Comparison:** the current S3 search at a matched **Lean-call** budget, and budget-matched independent restarts (Science claim C3).
- **Report:** gained and displaced solves, the share of proofs that use a proposed lemma, and how many proposals were true but unused.
- **Budget:** ≤ 10 GPU-hours on swart, after the batched-decoding study finishes or alongside it without degrading it.

**Stage 2: synthetic mechanism test (H-comp tier 1, extended).**
- **Environment:** the v2-D rewriting environment with a verified procedure library, held-out compositions k = 2–6, and an action space with three types: primitive, macro and stated-subgoal.
- **Supervision:** s0, s1 and shuffled-boundary s1.
- **Architectures:** dense (FLOP-matched and parameter-matched), R-LN, and a new **hypernetwork arm (family E)**. The hypernetwork arm must pass equivalence and gradcheck tests, and parameters and FLOPs must be matched.
- **Seeds:** 3 per arm.
- **Calibration stop:** run a ≤ 0.5 GPU-hour calibration first, and stop if no k gives 20–80% for dense s0.
- **Budget:** ≤ 6 GPU-hours.
- **Falsification:** the rules in `H_comp_assessment.md` §4.

**Stage 3: Lean training with typed actions. Needs Plum's approval; do not start.**
- **Proposal:** action-type tokens (tactic, supertactic, lemma), with supervision from stage 0's mined macros and stated-proposition steps.
- **Condition:** propose it only if stage 1 or stage 2 shows an effect beyond its controls. State the GPU, CPU and data costs.

## Deliverables and limits

- **Preregistration:** `reports/science_v2/programme_s/prereg.md`, covering all stages, hypotheses S1–S*, endpoints, controls, budgets and stopping rules. Freeze it before stage 0 outputs exist.
- **Reports:** one per stage in the same folder.
- **To Plum:** email when stage 0 is done, and again with stage 1 and 2 verdicts.
- **Compute:** all on swart. Total ≤ 16 GPU-hours and ≤ 40 CPU core-hours, in addition to the batched-decoding allowance.
- **Not authorized:**
  - Programme C checkpoints or Zahedi resources;
  - new benchmark material;
  - training on Lean data (stage 3);
  - learning-rate sweeps, RLVR, or any release.
