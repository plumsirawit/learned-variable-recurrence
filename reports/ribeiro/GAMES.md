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

## What has to improve?

| Outcome of an unchanged-parent search | Natural numbers | Real analysis | Combined |
| --- | ---: | ---: | ---: |
| No accepted nonclosing tactic and no close | 103 | 172 | 275 |
| At least one accepted nonclosing tactic, no close | 156 | 328 | 484 |
| Search closed, cold verification failed | 11 | 5 | 16 |
| Open proof, rejected under strict inventory | 41 | 47 | 88 |
| Strict proof | 5 | 0 | 5 |
| All attempts | 316 | 552 | 868 |

An accepted tactic can leave the goal unchanged. This table cannot
tell whether it made mathematical progress. Of 93 verified paths,
83 contained a single proposed tactic, which can itself be compound.
Only ten required multiple search actions. Of the 93 successes, 43
closed in the first expansion and 17 first closed after expansion four.
In the separate 512-file Mathlib comparison the parents had no accepted
move or close on 241/2,048 searches (11.8%), versus 275/868 (31.7%) here.
The Mathlib files were in pretraining and the environments differ, so the
difference is descriptive.

**Additional diagnostic decided after seeing the baseline.** Reject
unavailable actions while searching, using the respective game server's
syntax and inventory checks adapted to the interactive driver. Keep the
same four unchanged parents, seed and budget. Apply the original cold
and strict verifiers to every resulting proof. Replaying the 93 open
baseline paths through this filter admitted the five strict successes
and rejected the other 88. That is an implementation check on known paths.
Report this diagnostic separately from the fixed search comparison.

## Would mastering the games transfer?

Completing a memorized roster would establish fit. Transfer needs fresh
problems, different notation and longer combinations of the same actions.
A legal-action mask can improve compliance even if the policy never
learns a new mathematical fact. Separate the effects of the mask,
verified supervision and practice order.

[Polu et al.](https://arxiv.org/abs/2202.01344) found expert iteration useful
across statements with varied difficulty. [Goedel-Prover-V2](https://arxiv.org/abs/2508.03613)
combined progressively harder synthetic problems with verifier feedback
and weight averaging. Neither tests transfer from these two games at this
model scale.

My proposed test uses separate, approved training families.

1. Split by theorem family and upstream source before any rewriting or
   proof generation. Freeze unseen families and independent standard
   Mathlib versions for transfer. Supply only formal state, available
   declaration signatures and the permitted action vocabulary.
2. Start one step from the end of verified paths. Move the starting
   point back through longer suffixes, first with formal subgoals, then
   with no intermediate goal supplied. Require full independent replay
   before counting a resulting proof. Keep a mixture of earlier tasks.
3. Compare against identical supervision in shuffled order at equal
   updates, teacher calls and student search budgets. Measure new
   multistep proofs, losses of prior solves, candidate diversity, legal
   move rate and time. Evaluate both with and without scaffolding.
4. Try outcome-based RL only where rollouts include both verified and
   unsuccessful attempts. If all fail, generate more accessible verified
   exercises first. Penalize no-op cycles without treating a temporary
   increase in the number of goals as failure.
5. Lock the recipe using separate training files. Measure unattended
   transfer on fresh families and miniF2F Valid. Preserve Test for an
   approved confirmatory evaluation. The games remain evaluation-only.
   A future decision to use them for training would retire them as
   independent benchmarks.

## Transfer result · 30 December 13:48 UTC

The small EI treatment did **not** improve transfer. Counts below are
model–level outcomes over 217 levels and four models. Each group used
identical search settings. The groups share parents and problems.

| Group | Natural numbers strict / open (316) | Analysis strict / open (552) | No accepted move or close | Distinct proposals per call | Multistep open proofs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unchanged | 5 / 46 | 0 / 47 | 275 | 5.32 | 10 |
| Human control | 6 / 33 | 0 / 44 | 376 | 3.66 | 6 |
| EI | 5 / 33 | 0 / 43 | 356 | 3.76 | 6 |

| EI vs reference | Strict wins / losses | Open wins / losses | Net open |
| --- | ---: | ---: | ---: |
| Unchanged | 2 / 2 | 11 / 28 | −17 |
| Human control | 1 / 2 | 12 / 13 | −1 |

The four EI models together reached 14 distinct open natural-number
levels (two strict) and 15 open analysis levels (zero strict). The
human controls reached 16 (four strict) and 16 (zero strict).
No strict solution required multiple proposals on any of these runs.
No initial state reached the 1,200-character context limit.

The prediction loss on historical human actions rose by 0.0090–0.0118
nats per token after EI and 0.0089–0.0123 after human-only training.
Of 868 ordered first-call candidate lists, only 15 stayed identical
to the parent's after EI and 13 after human training. The search budget
allows eight sampled sequences, but repeated or invalid outputs leave
fewer distinct proposals. Both fits narrowed the returned sets and
increased the frequency of stalled searches. These observations cannot
isolate an effect of diversity from changes in tactic quality, the
update size, or transfer across domains. The controlled comparison
gives little reason to blame the machine-generated labels alone.

All eight fits passed the checks on parent loss, checkpoint digest,
update count and recurrent depths. The 1,736 follow-up searches used
1,804 GPU-lock seconds and 13,080 CPU seconds with zero integrity
faults and zero tactic timeouts. Game levels remained evaluation-only.

## Enforcing the inventory during search · 30 December 14:10 UTC

All 868 first calls matched the baseline on ordered proposals, goal
digest and recorded lengths. Only the interactive action checks changed.
The independent verifiers accepted all nine closes. There were zero
integrity faults and zero tactic timeouts. The diagnostic used 1,317
GPU-lock seconds and 9,954 CPU seconds.

| Unchanged model, early filtering | Natural numbers strict / 79 | Analysis strict / 138 |
| --- | ---: | ---: |
| D8-42M s1 | 1 | 0 |
| D8-42M s2 | 1 | 1 |
| R-LN-21M s1 | 2 | 0 |
| R-LN-21M s2 | 4 | 0 |
| Any parent | 5 | 1 |

Filtering kept all five strict successes and added four. Two gains
replaced open proofs that had violated the inventory. The other two
replaced paths that closed interactively and failed the cold check.
None of the 759 searches that previously failed to close became a
strict success. All nine used a single proposal. Of 868 searches, 570
never made an accepted move, 289 had a nonclosing move but did not
finish, and nine passed. The models tried 37,162 tactics over 6,910
policy calls, compared with 33,401 over 6,348 originally.

**Implication.** Enforcing legality helps when an early shortcut would
end the search. The missing skill is proposing useful legal moves and
combining them. The model has no inventory input. Test legal proposal
generation with available signatures, separately from removing bad
proposals. Keep independent task families for transfer, plus an
unscaffolded evaluation. An analogous [practice-order test](AUTONOMOUS_EI.md)
on verified Mathlib paths can be run now without training on these levels.
