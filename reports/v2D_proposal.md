# v2-D proposal (DRAFT, not preregistered): from executing algorithms to making decisions

Status: draft 2026-12-14 01:10 CET. Starts after v2-C is complete. Direction requested by the owner (via a
forwarded review); the trace-free / weak-supervision experiment approved for after v2-C (C2) becomes the
first block of v2-D. Will be preregistered and frozen before any core run.

## Question

Can small recurrent networks (< 10M parameters) learn **goal-conditioned selection and composition of
computational primitives** when the sequence of operations is *not* given in the input? Primary: does LVR
give measurable benefits over conventional neural policies at **matched parameters and matched inference
compute (including search)**? Nothing here assumes the original LVR hypotheses succeed.

## What changes from v2-C

In v2-C the rewrite rule is fixed and the network only executes it. In v2-D the network must choose which
primitive to apply, and where, to reach a goal. The environment is an exact symbolic system with a verifier,
so every episode has an unambiguous outcome and, for small instances, an optimal solution from exhaustive
search.

## Candidate tasks (exact environments in Python; small instances solvable by BFS / complete provers)

| ID | Task | Actions | Why |
|---|---|---|---|
| D1 | Permutation transformation: reach a goal permutation from a start using a fixed generator set | generator index | Simplest decision task; optimal lengths known; depth scales with distance |
| D2 | Equational proof search: rewrite s into t with given axioms (e.g. monoid / group / commutative ring) | (axiom, position, direction) | The core of `rw`/`simp`-style proving; exact checker |
| D3 | Propositional deduction (sequent calculus G3, classical and intuitionistic) | rule × formula | Complete prover gives labels; branching proofs |
| D4 | Lemma selection: D2 with a library of k lemmas, most irrelevant | lemma choice + D2 action | Premise selection, the bottleneck in real provers |
| D5 | Subgoal decomposition: goals that split into independent subgoals (conjunctions, case splits, induction-like schemas) | split / solve | Hierarchy; the natural test for Gate III |

Order: D1 → D2 → D3, then D4/D5 if D1–D3 give a clear signal. Train on small instances, test on larger
distance / depth, as in v2-C, with the extrapolation axes separated (problem size, solution length,
branching).

## Factors to separate

1. **Recurrence**: LVR loop (input-dependent number of iterations per decision) vs a stacked policy of equal
   parameters.
2. **Discrete working memory**: tokens the step reads and writes (as in v2-B/v2-C) vs continuous state only.
3. **Supervision**: imitation of optimal traces → answer/outcome-only (expert iteration from verifier
   success) → no traces (the C2 question).
4. **External search**: greedy policy vs policy + search (beam, best-first or MCTS) at matched total FLOPs.

Arms are a factorial subset, with the stacked Transformer policy (+ the same search) as the conventional
baseline. Gates II (sequential specialisation) and III (hierarchical decomposition) are revisited where
tasks have phases (D3) or sub-goals (D5).

## Measures

Success rate at fixed inference-compute budgets (FLOPs including search, plus wall-clock), solution length
vs optimal, extrapolation to larger instances, parameters total and active, and the deterministic solver as
a cost baseline (as in v2-C). Primary student budget < 10M parameters. No scaling-law study.

## Path to Lean: infrastructure assessment (from papers and repositories; not yet installed or tested)

- **NanoProof** (Kripner & Straka, arXiv 2610.11605; github.com/kripner/nanoproof). Open, AlphaProof /
  HyperTree-style prover for Lean 4: MCTS with a learned policy and value head, a 1B-parameter network,
  50.8% pass@16 on miniF2F-test, reported at far lower compute than HTPS and ABEL. It trains on LeanTree, a
  public dataset of ~260k proof-tree transitions from Mathlib, and talks to Lean through the LeanTree server.
  **Fit:** the most complete open training-and-search pipeline. A < 10M LVR policy could replace its
  network for a controlled small-model comparison with the search held fixed.
- **Nazrin** (Aniva, Oikawa, Dill, Barrett, FMCAD 2026, arXiv 2602.18767). A GNN prover for Lean 4 over a
  small finite set of "atomic tactics" that the authors argue is complete. A transposing atomisation turns
  any proof term into atomic-tactic sequences, and ExprGraph represents expressions as graphs. Trained and
  evaluated on consumer hardware.
  **Fit:** the closest match to a small discrete policy. A finite action space and local graph structure
  suit a local recurrent step. The completeness claim should be checked before relying on it.
- **LeanDojo-v2** (successor of LeanDojo/ReProver; the original library is deprecated). End-to-end
  library: repository tracing and data extraction, Pantograph-based interaction, retrieval, proof search.
  Tracing Mathlib needs ~1 h on 32 CPUs and ≥ 32 GB RAM.
  **Fit:** standard data extraction and interaction, and premise-selection data for D4-style work. It is
  LLM-oriented and heavier than needed for the first integration.

**Plan:** stay in Python symbolic environments for D1–D5 (fast, exact, CPU-only). Then pick one integration
route after a short hands-on check:
- (a) the NanoProof/LeanTree pipeline with a small LVR policy;
- (b) Nazrin's atomic-tactic action space with an LVR step over ExprGraph.

LeanDojo-v2 is used for data if needed. Lean integration is not started before the D-tasks give a positive
signal.

Sources: arxiv.org/abs/2610.11605, github.com/kripner/nanoproof, arxiv.org/abs/2602.18767,
arxiv.org/pdf/2611.09048, github.com/lean-dojo/LeanDojo (all accessed 2026-12-14 via search snippets).
