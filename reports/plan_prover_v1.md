# LVR-Prover v1: plan (DRAFT, not preregistered), 2026-12-14 20:10 CET

This follows the owner-forwarded review (14 Dec, 19:00) and the v2-D evidence (`reports/roadmap_D2c_prover.md`,
`reports/v2D2b_conclusions.md`, `reports/v2D2c_conclusions.md`).

**Prerequisite:** a Lean 4 toolchain. The system Lean is 4.0.0-m2 (2021, unusable) and the home directory
has 177 MB free. The plan is elan + Lean 4 + the Mathlib cache in `/tmp/lvr-spongn`, which is waiting for
the owner's OK.

## Design principles (each tied to evidence)

| principle | evidence |
|---|---|
| Structured actions (tactic template + argument pointer), not free text | D2b: only the pointer policy bootstraps from outcomes; the writer never does |
| Explicit proof state: goal(s) + hypotheses as a term graph / token band | D2c: local structure + global tokens generalise 4× in object size; global attention does not, and gets worse at 5M |
| Verified expert iteration from a handful of demonstrations | D2b: 8× fewer demonstrations; 16 instances suffice to start; the Lean kernel checks every step |
| External search (best-first / beam over proof states) | D1 H5d, D2c H8f: +13–25 points; internal recurrence gave nothing |
| Recurrence only as an ablation (fixed rounds) | D1, D2a, D2c: extra iterations hurt beyond the trained count |
| About 5M parameters, with matched conventional baselines | owner target; D2c: size alone does not help, so the comparisons must be matched |

## Milestones

- **M0, infrastructure (about 1 day after approval).**
  - Install elan + Lean 4 + Mathlib (`lake exe cache get`) into `/tmp/lvr-spongn`.
  - Set up a Python ↔ Lean REPL bridge (leanprover-community/repl, or Pantograph), with tactic
    application, goal-state extraction and timeouts.
  - Throughput test: tactic applications per second per core, which determines the search budget.
- **M1, synthetic Lean domain.** A generator of equational goals with known proofs, so the D2 lessons
  transfer directly:
  - commutative-monoid and group identities;
  - list/`Nat` arithmetic identities;
  - the braid relations as hypotheses.
  - Actions: `rw [h]` / `rw [← h]` with a hypothesis pointer and an occurrence index; `simp only
    [h₁, …]` over chosen lemmas; `rfl`; `ring_nf` as a terminal macro.
  - Test on larger terms and longer proofs than trained, as in D2c.
- **M2, policy and search.** Proof-state encoder: tokenised goal with a local band plus g global tokens
  (L4g4-style), plus a hypothesis list; about 5M params. Policy over the structured actions, and a value
  head. Search: best-first with policy and value, reported with node-budget curves.
- **M3, expert iteration.** Start from k ∈ {16, 128} demonstrations. Lean-verified proofs go into the
  buffer with shortest-proof selection. Use a curriculum on proof length, because D2b's outcome-only
  bootstrapping was seed-dependent without one.
- **M4, a real slice.** A curated subset of miniF2F or Mathlib lemmas within the action set (algebraic
  normalisation, simple `Nat`/`List` lemmas). Report pass@budget against the baselines.

## Baselines (matched parameters and search budget)

1. A plain transformer policy over the goal text (ReProver-like, without retrieval), with the same search.
2. Search without learning: BFS or best-first with a uniform or heuristic prior (D2c R0 analogue).
3. Lean's own automation as a reference, not a competitor: `simp`, `aesop`, `omega`, `decide` where
   applicable.
4. Where feasible, existing small open provers on the same slice, with their published numbers and costs.

## Ablations

- Encoder: local + global vs global attention.
- Recurrence: fixed-round shared core vs stack, at matched parameters.
- Expert-iteration rounds.
- Number of demonstrations.
- Search budget.

## Risks

- **REPL throughput** may cap expert iteration. Mitigation: synthetic domains with cheap goals, batched
  REPL processes on CPU (up to the 96-core budget).
- **Disk:** Mathlib oleans are about 5–6 GB in `/tmp`, which is ephemeral. The install script must be
  reproducible.
- **Action-set coverage:** a restricted tactic set solves only a slice. Report coverage honestly.

## Update 2026-12-14 20:40: owner-forwarded review (Prover v1 approved)

- **Encoder:** local + global (graph or band + global tokens) is the initial choice. A conventional
  global-attention baseline is kept in every comparison. Continuous recurrence is an optional ablation.
- **Extensible action interface.** The policy emits either:
  - (a) an environment-executed structured action (tactic template + pointers), as now; or
  - (b) a learned state-transition proposal: the next goal state (or a `have`/`show` step) that Lean must
    verify, as in the D2 writer.

  Both go through one `propose(state) -> [candidate]` / `verify(state, candidate)` interface, so (b) can be
  added later without changing search or expert iteration.
- **Evaluation separates atomic reasoning from automation.** Every result table reports two tracks:
  - **atomic:** the agent may use only atomic tactics, i.e. single rewrites with explicit arguments,
    `intro`, `apply`/`exact` with a named lemma, `constructor`, `cases`;
  - **+automation:** `simp`, `ring`, `omega`, `aesop`, `linarith`, `decide`, ... allowed as actions.

  Lean's own automation alone is also reported as a reference.
- **Scope:** no further synthetic research phases. The AC-monoid domain (M1) is only the pipeline check of
  the Lean loop: simulator = Lean, verified 384/384. It is reported as such, not as a research block. M4
  (real Mathlib/miniF2F goals) is pulled forward.
- **Next major hypothesis**, after a functioning small prover: automatically discovered variable-duration,
  hierarchical micro-strategies, i.e. learned macro-actions or options over the atomic action space.

## Update 2026-12-14 20:55: training stages and evaluation tiers (owner-forwarded review)

**Training stages:**

| stage | content | status |
|---|---|---|
| 1 | Synthetic Lean theorems with exact demonstrations (BFS-optimal proofs), to establish the architecture and the proof-search pipeline | **now**: AC-monoid domain, simulator = Lean (384/384) |
| 2 | Verified expert iteration with an increasing-difficulty curriculum (proof length, term size) | **next**: the D2b recipe, Lean-verified |
| 3 | Broad training on existing Mathlib proof traces (REPL allTactics tracer, LeanDojo, LeanTree or Nazrin-style atomic actions), with premise selection | later; dataset + premise-selection plan to be written once the initial prover works |
| 4 | Optional behavioural distillation from an open-weight prover (e.g. Kimina): every generated proof Lean-verified and converted to our structured actions; the teacher is never an inference dependency | optional |

A note on stage 3 preparation already done. A first tracing pass of Mathlib (Algebra, Data/{Nat, Int, List,
Finset}, Logic, Order, NumberTheory; about 2.3k files, a few CPU-minutes) was started before this review, to
measure the tracer. Its output stays in `/tmp/lvr-spongn/traces` for the stage-3 plan. It is not used for
training until stages 1–2 produce a working prover.

**Evaluation tiers**, always split into atomic-only and +automation tracks, with parameter-matched neural
baselines (text transformer, global attention) and non-neural baselines (BFS / best-first with a uniform or
heuristic prior; Lean automation alone):
1. Synthetic generalisation: larger terms and longer proofs than trained.
2. Held-out Mathlib theorems: file-level split, no train/test overlap.
3. A curated miniF2F slice.
4. Full miniF2F.

**Hygiene:**
- Train/dev/test separation is fixed before training.
- A leakage audit covers statements, names and normalised goal strings between the trace data and the
  test theorems. miniF2F statements are checked against Mathlib and the training traces.
- Every reported successful real-theorem proof is re-verified independently: the full proof is written to
  a fresh `.lean` file and checked with `lake env lean`, outside the search REPL.
