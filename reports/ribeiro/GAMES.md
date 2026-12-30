# Lean game benchmarks and a small transfer experiment

30 December 2026 · Baseline first. All four unchanged Programme C pass-four
checkpoints run before the transfer fits. Keep game problems, solution
scripts, hints and search traces out of all updates. This is an exploratory
transfer test. A previously seen mathematical fact can recur in a game.

## Sources and scoring

- [Natural Number Game](https://github.com/leanprover-community/NNG4/tree/7d84b801ceb2e768adedd185b3bda8d0130f0cb6)
  uses Lean 4.37.0. All 79 active levels across nine worlds passed exact
  starting-goal comparison. Four rendered displays recur beyond the 75
  distinct displays. Each level retains its own context and inventory.
- [Real Analysis Game](https://github.com/AlexKontorovich/RealAnalysisGame/tree/930c38333b2edcc3ad27c5f68b9f09210cfaaf62)
  uses Lean 4.26.0. Use the levels exported by the pinned build.
- Use each native dependency manifest. Exclude unused and obsolete source
  files. Construct a fresh declaration from the level's own prefix and
  signature. Omit the solution and subsequent declarations. The policy
  receives rendered Lean goals only. Check the ordered starting goals
  against the official game runner before scoring, then again at search
  start. The Natural Number Game defines custom arithmetic notation, so
  compile the evaluation driver in a separate Lean module.
- Give each level eight best-first expansions of up to eight proposals,
  temperature one, seed 41 and the plain cached decoder. No reference hints,
  game-specific prompting, restarts with new samples or per-game tuning.
  Evaluate independently with prerequisites available. A model does not
  have to pass every earlier level to attempt a later one.
- **Strict solves** require independent cold verification in the truncated
  environment, no dependency on the sorry axiom, and acceptance by the
  pinned game runner at difficulty 2 with an empty extra inventory.
  **Open solves** require that same cold check and acceptance at difficulty
  0 or 2. Only run the full game environment for checks. Report both.
  Search stops at the first close. It does not resample after a rule
  violation, so a rule-aware policy could do better. Count timeouts and
  integrity failures separately.

## Training choice made before any game scoring

Use D8-42M seed 1's 32-expansion acquisition on disjoint v0.3.2 training
files from Algebra, Analysis, Data, NumberTheory, Order and Topology.
Drop paths whose goal list exactly matches a game root. Apply the same
blind exclusion to replay. The game data supply no labels. This measures
transfer from independent problems, including transfer across model families.

- **Student.** Sample a proof state uniformly, then draw uniformly from
  up to eight distinct tactics at that state, including both verified
  path tactics and eligible human actions.
- **Human control.** Sample the subset of collected states with matching
  human actions and draw from those actions alone. This matches extra
  exposure counts. New states and new tactics can both contribute to
  the student contrast.
- Both arms start at the corresponding parent with its AdamW state.
  Use 16 sampled rows and the same 48 replay rows per step. Use 256
  updates, 26-step warm-up, cosine decay with a 10% floor, nominal peak
  learning rate 1e-5, gradient clipping at one and equal weighting per
  tactic sequence. Keep the final checkpoint. Compare paired gains and
  losses against the parent and the human control on both games.

## Readiness and run log

Both games built against their pinned Lean and dependency revisions. The
Real Analysis Game exported 139 level slots from 44 worlds. One slot has
no game statement. The file with two statement commands contributes the
single target exposed by the runner. All **138 playable levels** have
distinct initial goal displays. All **217/217** playable levels across
the two games matched their native ordered goal lists exactly before
scoring. Both verifiers passed synthetic positive and negative checks.

The first baseline ticket joined the GPU queue on 30 December at 12:36
UTC behind the ongoing D8 acquisition batch. The series has 868 searches
and precedes the transfer fits. Its results are separate from C1b.

## Unchanged parents · 30 December 13:09 UTC

These counts are first verified proofs at eight expansions. Open includes
strict. The union counts a level once even if several models solved it.

| Programme C parent | Natural numbers strict / 79 | Open / 79 | Real analysis strict / 138 | Open / 138 |
| --- | ---: | ---: | ---: | ---: |
| D8-42M s1 | 0 | 9 | 0 | 13 |
| D8-42M s2 | 1 | 11 | 0 | 11 |
| R-LN-21M s1 | 2 | 14 | 0 | 11 |
| R-LN-21M s2 | 2 | 12 | 0 | 12 |
| Any parent | 3 | 20 | 0 | 16 |

Across the 868 searches, 109 paths closed and 93 passed the independent
prefix and native checks. Five passed strict mode. Of the other 88,
73 used something unavailable in the game and 15 used something locked
with no extra inventory. Classify unavailable first when both occur.
Two tactic timeouts and zero integrity faults. Charges were 1,326
GPU-lock seconds and 9,961 CPU seconds.

Each proposal was generated by a generic Lean policy with no inventory
input. This baseline tests how often its first proof is already compliant.
It does not estimate what a game-aware search could solve. We preserve
that distinction and keep the search fixed for the transfer comparison.

## Small transfer fits · 30 December 13:09 UTC

The frozen subject selection retained 932 Mathlib statements, of which
462 yielded a verified proof. The pool has 629 states, including 575 with
eligible human alternatives. Of 629 verified path pairs, 137 were new
against eligible replay. All 462 paths passed the game-root exclusion.
The student has 543 multi-positive states. The human arm has 530.
Eight paired fits started after baseline completion.
