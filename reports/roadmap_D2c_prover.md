# Roadmap after v2-D2b: one focused D2c, then LVR-Prover v1 (draft, 2026-12-14 19:05 CET)

This follows the owner-forwarded review of 14 Dec, 19:00:
- finish D2b;
- run one focused D2c on generalisation to larger objects (structural or graph representations,
  local plus global communication);
- then move to a Lean prover instead of growing the synthetic suite.

The prover has these priorities: structured actions, explicit proof states, verified expert iteration and
external proof search. Internal recurrence is an independently evaluated component, not an assumption.
The model targets about 5M parameters, with strong conventional baselines. Negative results and method
limits stay documented.

## Evidence this builds on

| finding | source |
|---|---|
| A discrete, local, trace-supervised step extrapolates exactly (algorithm execution) | v2-B, v2-C |
| About 1k traced instances suffice; verified self-training substitutes for traces | v2-C2 |
| Continuous fixed-T recurrence adds nothing on decisions; extra test-time passes hurt | v2-D1, D2a |
| External search over a cheap policy beats internal iteration by 13–18 points | D1 H5d |
| The network can execute its own rewrite (writer ≈ policy) | D2a H6a |
| Global-attention decisions fail on unseen object sizes, and the outcome depends on the seed | D2a H6d, all arms |
| Expert iteration on step-verified proofs cuts the demonstrations needed; outcome-only bootstrapping is possible but seed-dependent | D2b (final numbers pending) |

## D2c (one block): size generalisation of goal-conditioned rewriting

The task is braid-monoid rewriting as in D2a/D2b. Training uses n ≤ 12; tests use n ∈ {16, 24, 32, 48}
at fixed d ∈ {4, 6}, plus d up to 16 at n = 12. Larger objects use the same alphabet, so no unseen
tokens appear. Only the representation and communication pattern change:

| arm | communication | notes |
|---|---|---|
| G (baseline) | global attention over [u; t] with RoPE (= D2a P-S4) | fails on size in D2a |
| Lw | local band of ±w positions over aligned (u_i, t_i) pairs only | length-invariant by construction; may lack needed global information |
| L+g | local band plus a few global summary tokens (read/write), selection by pointer | local plus global communication |
| MP-r | message passing on the position graph (edges i ~ i±1, u_i ~ t_i), r rounds with shared weights; r scales with n at test | the recurrent component, evaluated independently: r fixed vs r ∝ n |

Changes from D2a/D2b:
- **Set-valued loss:** −log Σ over optimal moves, as in D1. The canonical "leftmost optimal move" target
  needs global knowledge, which would handicap local arms by construction.
- **Search:** each arm is also evaluated with best-first or beam search at matched node expansions.
- **Expert iteration:** the best D2b recipe is used for the final arm.

Body sizes are about 2M as in D2a. The best D2c arm is re-run at about 5M to check that the conclusion
holds at the prover's size.

## LVR-Prover v1 (Lean 4), first milestone

- **Environment:** a Lean 4 REPL or Pantograph-style interaction giving explicit goal states and tactic
  application with checking. Start from a restricted tactic set over a narrow domain, such as equational
  and algebraic goals (`rw`, `simp only [...]`, `ring_nf`, `constructor`, `intro`, `exact`), where
  synthetic theorem generators give unlimited training goals with known proofs. Then move to a curated
  miniF2F-style slice.
- **Policy:** a structured action (tactic template + premise/position pointer) over a graph or sequence
  encoding of the goal state, about 5M parameters. The representation follows the D2c winner.
- **Training:** a small set of demonstrations, then verified expert iteration. The Lean kernel is the
  verifier, so only checked proofs enter the buffer.
- **Search:** best-first or MCTS over proof states with a learned value and the policy prior, with node
  budgets reported.
- **Baselines at matched parameters and search budget:**
  - a plain transformer policy over goal text (ReProver-like, without retrieval at first);
  - the same policy with BFS/best-first and no learning (heuristics only);
  - where feasible, existing small open provers.
- **Ablations:** recurrence on or off (internal iterations per decision), discrete working-memory state,
  search budget, expert-iteration rounds.
- **Infrastructure:** to be decided after a short hands-on check (NanoProof/LeanTree, Nazrin atomic
  tactics, LeanDojo-v2). An install check of Lean 4 + Mathlib on ribeiro comes first (disk, toolchain,
  CPU time for building Mathlib).

## Method limitations carried forward (to fix or disclose)

- Test sets were looked at as runs finished (disclosed in each preregistration).
- Pilots in D1/D2a used the test generator (disclosed); D2b pilots used dev data.
- Wall-clock costs are measured on a shared machine and are indicative only.
- The synthetic tasks have exact BFS references, so there is no claim of practical speed. Prover
  baselines must be real.
