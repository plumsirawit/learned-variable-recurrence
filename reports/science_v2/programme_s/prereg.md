# Programme S: recursive lemma proposal (preregistration, all stages; frozen 2026-12-28 22:27 CET)

**Authority:** director notes 1c66cb8 (Programme S) and 1f5600a §2 (amendment: hindsight lemmas, 30 core-h for stage 0, hypernetwork arm kept), on Plum's instruction.

**Status:**
- All results are **development data**.
- miniF2F and PutnamBench stay quarantined in every stage, as do the Mathlib locked test and the Track C reserves.
- No Programme C checkpoint or Zahedi resource is used.
- Stage 3 is not authorized.

**Disclosure of what was looked at before freezing:**
- The v0.4 dataset card, the parquet schemas, and the event-kind counts and one file's event tree in `raw/part-00001.parquet` (19,143 of 3,438,698 events). These were used only to write the definitions below.
- No stage-0 quantity has been computed.

## 0. Hypothesis and claims

**Plum's hypothesis (H-S).** At each goal a policy chooses one of three actions:
1. a tactic;
2. a supertactic, i.e. a reusable tactic sequence;
3. a stated lemma (`have h : T`).

The policy recurses on the lemma's goal and on the continuation, so its depth is set by the problem. This is learned *variable* recurrence moved from network depth to proof structure.

**Secondary (H-S-arch).** Weight-tied recurrent models (R-LN) and a state-conditioned hypernetwork (family E) use this structure better than dense models at matched compute.

**What each stage can claim:**

| stage | question | claim type |
|---|---|---|
| 0 | Is there enough lemma and supertactic signal in human Mathlib proofs, and in hindsight cuts, to supervise H-S? | descriptive; it gates the stage-3 design |
| 1 | Does AND/OR decomposition with lemma proposals from *existing* 5M models gain verified solves at matched Lean calls? | S1, a search-side test on Lean dev data |
| 2 | Do the three action types plus procedure supervision give compositional generalization, and does recurrence or the hypernetwork use it better? | S2a/S2b, a mechanism test labelled "synthetic" |
| 3 | Train on Lean with typed actions | proposal only; needs Plum |

**Positioning** (each citation to be verified against its source before the first stage report cites it; listed here as the comparison set):
- Draft, Sketch, and Prove (Jiang et al., 2022);
- HyperTree Proof Search (Lample et al., 2022; AND/OR goal search);
- LEGO-Prover (Wang et al., 2023; growing lemma libraries);
- POETRY (Wang et al., 2024; recursive level-by-level proving);
- DeepSeek-Prover-V2 (2025; subgoal decomposition);
- Goedel-Prover-V3 (self-stated helper lemmas; as reported in H_comp_assessment §3).

The only novelty that could be claimed is the link to small recurrent and hypernetwork architectures under a matched-compute protocol. Recursive decomposition itself is prior art.

**Do not repeat:** test-time depth extrapolation of R (C0 gate (iii) failed: r = 2 ≈ r = 3, and more loops hurt).

## 1. Stage 0: measurement (CPU only)

**Data:**
- `plumsirawit/LVR-FormalMath-v0.4`, revision `462fc86c91cbda13000023d2bdb4488a1f81a96b`. Its parquet files are byte-identical to v0.3.2. Checksums are verified against `SHA256SUMS` before use.
- **Only rows whose file has `lvr_historical_split = train`** (6,030 files). Dev and test rows are dropped on load and never counted.
- The local copy lives in `/tmp/lvr-spongn/formalmath_v04` and is not committed.

### 1.1 Definitions (fixed now)

All definitions use the `raw` view restricted to `original = true` events, with spans `[start, end)` compared as (line, column) pairs, within one file.

- **Proof unit:** an original `Lean.Parser.Term.byTactic` event whose span lies inside no other original `byTactic` span. These are the outermost `by` blocks. Inner `by` blocks (for example `have h : T := by …`) belong to their outermost unit and add nesting.
- **Sequence:** an original `Lean.Parser.Tactic.tacticSeq1Indented` or `tacticSeqBracketed` event.
- **Step:** an original event that is neither structural (kinds `tacticSeq`, `tacticSeq1Indented`, `tacticSeqBracketed`, `byTactic`, `by`, `null`, `«;»`, `«]»`, `«<;>»`, `Lean.cdotTk`) nor a token-only fragment, and whose smallest enclosing original event is a sequence.
  - A step's **level** is the number of sequences enclosing it inside its proof unit, with 1 = top level.
  - A **top-level step** has level 1 in its proof unit.
- **Proof length:** the number of top-level steps. A **multi-step proof** has length ≥ 2.
- **Nesting depth of a proof:** the maximum level over its steps. Nested `by` blocks and `·` focus blocks count through their sequences.
- **Stated-proposition step (human lemma).** The step's tactic text, after stripping leading whitespace, matches one of:
  1. `have` / `haveI` / `replace` with a type ascription: a `:` at bracket depth 0 before any `:=` or `|`;
  2. `suffices` with a type ascription;
  3. `obtain` / `rcases` … `:` T (an explicit type, as in `obtain ⟨x, hx⟩ : T`);
  4. `show` T;
  5. `calc`, where every calc step states a relation;
  6. `have` / `suffices` *without* an ascription, counted separately as **unstated**: its type comes from the term, so it is not a stated proposition.

  The count covers steps at any level. The **statement T** is the text between the first depth-0 `:` and the following depth-0 `:=` (or the end of the step for `show`, `suffices … by`, and `obtain` without `:=`). For `calc`, the statement is the first relation line.
- **192-character cap:** the Programme C training filter drops pairs whose tactic text exceeds 192 characters. Per stated-proposition step, report:
  - (a) the whole step exceeds 192 (dropped from training);
  - (b) the step exceeds 192 but `have h : T` alone fits within 192, i.e. the statement survives if the proof part were a separate action;
  - (c) T alone exceeds 192.
- **Goal window:** the last 1,200 characters of the rendered goal list (Programme C rendering). Record whether T fits within the window and how many characters of the window the parent goal leaves.

### 1.2 Supertactic and macro measures

- **Step head:** the first identifier token of the step text, for example `simp`, `rw`, `exact`, `refine`, `obtain`; `·` focus blocks are reported as `·`.
- **Normalized step text:** whitespace runs collapsed to one space, and local hypothesis names (identifiers bound by `intro`, `obtain`, `rcases` patterns or `have` names inside the same proof) replaced by positional placeholders.
- **n-grams:** contiguous runs of n = 2, 3, 4 top-level steps in the same sequence, at two granularities: **head n-grams** (templates) and **text n-grams** (exact macros).
  - Report the 50 most frequent of each with count, number of distinct proofs and number of files.
  - Report the share of multi-step proofs that contain at least one n-gram occurring in ≥ 20 distinct proofs.
- **Macro library M ∈ {16, 64, 256}:** text n-grams chosen greedily by *saved steps* = (n − 1) × (non-overlapping occurrences), recomputed after each pick.
  - Apply the library greedily, left to right, longest first.
  - Report the share of proofs shortened, the mean and median saved steps per shortened proof, and the total reduction in top-level steps.
  - Repeat with head templates for comparison. A template saves steps only as a scaffold; its arguments remain.
  - **Selection and evaluation split:** choose the library on files whose SHA-1 file hash (as in the dataset card) ends in an even hex digit; report coverage on the odd half. This keeps the macro counts from being evaluated on their own selection data.

### 1.3 Hindsight lemmas (amendment 1f5600a)

- **Candidate:** for each multi-step proof, the goal list recorded immediately before top-level step i, for i = 2 … length.
  - The candidate **T_i** is the first goal of that list, i.e. its hypotheses and its `⊢` target.
  - T_i has a known proof: steps i … end of the human proof, restricted to that goal.
- **Per candidate:**
  - the length of the target string and of the full rendered goal;
  - whether `have h : <target>` fits within 192 characters;
  - whether the rendered goal fits within the 1,200-character window;
  - the number of goals in the list (> 1 means the cut leaves side goals).
- **Distinct from the parent:** the normalized target (whitespace collapsed, inaccessible-name daggers `✝` and superscripts stripped) differs from the normalized target of the proof's first goal.
- **Duplicates:** the number of candidates whose normalized target also occurs in another proof, together with the number of distinct normalized targets.
- **Lean check, fixed random sample of 500:**
  - **Sample:** `random.Random(20261230)` over the sorted list of (file, ordinal) keys of candidates that are distinct from their parent.
  - **Check:** the state before step i is reached with the Mathlib harness in prefix-env mode, replaying the human proof's first i − 1 top-level steps. Then each of `rfl`, `simp`, `omega`, `norm_num`, `linarith`, `decide` and `aesop` is tried separately, with a 10 s limit per call.
  - **Report:**
    - the share closed by at least one tactic, overall and per tactic;
    - the share **unreachable**: the replay fails, which is recorded per reason and not counted as either outcome;
    - the Wilson 95% interval.
  - CPU only, with `CUDA_VISIBLE_DEVICES=""`.
- **Comparison:**
  - hindsight candidates per multi-step proof against human stated-proposition steps per proof;
  - the estimated count of **non-trivial, cap-fitting hindsight lemmas**: candidates distinct from their parent, fitting within 192 as `have`, and not closed by single automation (extrapolated from the sample with its interval).
- **Stage-3 sketch (proposal text only):** how a stage-3 mix would draw T from three sources: human stated steps, hindsight cuts, and later search-derived utility (lemmas whose use shortens verified proofs).

### 1.4 Optional

After both Programme C waves are reconciled, and not before, ask Zahedi for one aggregate: how many verified Programme C proofs contain a stated-proposition step under definition 1.1.

### 1.5 Stage-0 decision rules (fixed now; they gate the stage-3 design, not stages 1–2)

- **"Human lemma signal is thin":** fewer than 10% of multi-step train proofs contain a stated-proposition step that survives the 192 cap (class (a) excluded).
- **"Hindsight compensates":** the estimated number of non-trivial, cap-fitting hindsight lemmas is at least 10× the number of cap-surviving human stated steps, and at least 50,000.
- **"Supertactics are viable":** a 64-macro text library, evaluated on the odd half, shortens at least 10% of multi-step proofs.
- If the human signal is thin and hindsight does not compensate, a stage-3 proposal must rely on teacher scaffolds (item D) for T, and stage 0 says so.

**Budget:** ≤ 30 CPU core-hours (cap). Internal target ≤ 12, keeping room for stage 1's Lean CPU.
**Output:** `reports/science_v2/programme_s/stage0_measurements.md` with aggregates only (no per-item lists or proof text beyond the top-50 n-gram tables, which are public Mathlib text). Email Plum on completion.

## 2. Stage 1: AND/OR goal-decomposition search with existing models (no training)

**Method:**
- An opt-in mode in `m4_search.py`, off by default.
- Every open goal is its own node. A tactic that leaves several goals creates an AND node whose children are proved independently. A `have h : T` (or `suffices`) proposal creates a lemma child (T) and a continuation child (the goal with h).
- Solved subgoals are cached by normalized goal text and reused across branches.
- A proof is assembled from solved children and checked by the **unchanged independent full-file verifier**. Only verified proofs count.

**Models:**
- The B2 5M checkpoints already on swart: three training seeds of the B-samp arm, the best 5M arm in B2 Phase I and the replication.
- The exact checkpoint paths and hashes are fixed in a stage-1 addendum before any stage-1 search.

**Panel:** the 710-theorem dev panel, at the B2 search settings except the budget.

**Arms (paired by theorem and search seed; seeds 11 and 12):**
1. **S3**, the current search, at a **matched Lean-call budget** L.
2. **AO**, the AND/OR search with lemma proposals, at budget L.
3. **AO-split**, AND/OR over multi-goal states only: lemma proposals are treated as ordinary tactics with no lemma child. This separates goal splitting and caching from lemma proposal.
4. **Restarts**, independent S3 restarts whose total Lean calls equal L (claim C3).

L is set in the addendum from the B2 32-expansion runs' mean Lean calls per theorem, before any AO run.

**Hypothesis S1:** AO beats both S3 and Restarts at matched L.
- **Primary endpoint:** verified solves (mean over 3 checkpoints × 2 seeds), AO − max(S3, Restarts).
- **Test:** pooled exact McNemar on discordant theorem-seed pairs, plus a two-stage bootstrap 90% CI (theorems, then checkpoints).
- **Supported:** Δ ≥ +2 points of the panel and the 90% lower bound > 0.
- **Not supported:** the 90% CI lies within ±1.5 points, or the AO gain does not exceed the AO-split gain. In the second case the gain is attributed to splitting and caching, not to lemma proposal.
- **Mechanism counts (descriptive):**
  - the share of AO proofs that use a proposed lemma;
  - proposals per theorem;
  - proposals proved true but unused;
  - gained and displaced solves against S3;
  - cache hits.

**Budget and stops:**
- ≤ 10 GPU-h on swart, after the batched-decoding study or alongside it without degrading it.
- Lean CPU within the Programme S total (§5). If the addendum's projection exceeds the remaining CPU, stage 1 runs seed 11 only and says so.
- **Stop** if, in a 50-theorem smoke run, the models propose a stated lemma in fewer than 1% of expansions. AO would then be untestable with these models. Report and propose a lemma-prompting variant to the director.

## 3. Stage 2: synthetic mechanism test (H-comp tier 1, extended)

**Environment:**
- The v2-D rewriting environment with a verified procedure library of K named macros. Training covers k = 1 and a subset of ordered pairs. Held-out compositions use k = 2–6.
- **Action space with three types:** primitive move, macro (supertactic) and stated subgoal. A stated subgoal names an intermediate word that is proved recursively, then continued from.

**Supervision:**
- **s0:** flat primitive traces.
- **s1:** procedure boundaries plus stated intermediate states.
- **s1-shuffled:** s1 tokens with boundaries placed at random. This controls for "more tokens" against "structure".

**Architectures:**
- **D:** dense, FLOP-matched and parameter-matched.
- **R-LN:** weight-tied.
- **E:** hypernetwork, `W[t] = W₀ + U diag(g[t]) Vᵀ` (Programme D family E).
  - E must first pass an equivalence test: g ≡ 0 reproduces the dense base exactly.
  - It must pass a gradcheck in float64.
  - Parameters and training FLOPs are matched to D within 5%, with the profiler numbers reported.
- **Seeds:** 3 per arm.

**Calibration stop (≤ 0.5 GPU-h):** run first. Stop if no k gives 20–80% verified success for D × s0; there would be no discriminating regime.

**Hypotheses (rules from H_comp_assessment §4, applied per contrast):**
- **S2a (recurrence):** (R × s1 − R × s0) − (D × s1 − D × s0) on unseen k ≥ 2.
- **S2b (hypernetwork):** the same with E in place of R.
- **Not supported:** the interaction is within ±3 points with its 90% interval including 0, or s1's gain does not exceed s1-shuffled.
- **Supported in scope:** the interaction is ≥ 5 points, the 90% interval excludes 0 across 3 seeds, and it grows with k (positive slope over k = 2–6).
- **S2c (descriptive):** the use of the stated-subgoal action at test time by arm and k.
- Every result is labelled "synthetic". The Lean claim would need stage 3.

**Budget:** ≤ 6 GPU-h, including calibration. Report with the stage-1 verdict, and email Plum.

## 4. Stage 3 (not authorized)

- **Content:** action-type tokens (tactic, supertactic, lemma) and supervision from stage-0 macros, human stated steps and hindsight lemmas, with teacher scaffolds from item D as a third source.
- **Condition:** propose it to Plum only if S1 or S2a/S2b is supported. State the GPU, CPU and data costs.

## 5. Budgets, order and reporting

- **Programme S total:** ≤ 16 GPU-h and ≤ 40 CPU core-hours on swart, in addition to the batched-decoding allowance.
  - Stage 0 ≤ 30 core-h (target ≤ 12).
  - Stage 1 ≤ 10 GPU-h.
  - Stage 2 ≤ 6 GPU-h.
  - CPU left after stage 0 goes to stage 1's Lean calls.
- **Order:** stage 0 → stage-1 addendum (checkpoints, L, CPU projection) → stage 1 → stage-2 calibration → stage 2. Stages 1 and 2 can overlap if the GPU allows.
- **GPU:** every GPU job goes through gpucoord. CPU jobs set `CUDA_VISIBLE_DEVICES=""`.
- **Git:** only aggregates go in. Per-item records stay in `/tmp/lvr-spongn/programme_s/`.
- **Email Plum:** at stage-0 completion, and with the stage 1 and 2 verdicts.
- **Deviations:** any deviation from this preregistration is recorded in the stage report with its reason, before the affected outcome is read.
