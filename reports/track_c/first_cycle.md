# Independent architecture review · first Track C cycle

**Audit note.** Read the historical Mathlib site counts alongside [C00P](experiments/C00P.md). Nested proofs and structure fields can be counted as the first goal of a declaration. After conservative exclusion, C14b retains 402 of 415 exclusive proofs at 43.91% savings. C19 retains only 49 of 54 and misses recall.

**Recommendation.** Keep exact execution and search as the reference system. There is evidence that representing conserved objects makes a small local policy much better on one family of synthetic rewrites. There is also evidence that a cheap structural rule can reduce the average cost of Lean automation at some loss of coverage. Neither finding establishes that learned recurrence replaces model scale. No GPU request is justified by these results.

[Assessment of prior LVR evidence](assessment.md) · [literature and verification register](literature/audit.md) · [ranked hypotheses](ROADMAP.md) · [current jobs and blockers](STATUS.md) · [experiments](experiments) · [run instructions](../../track_c/README.md)

## What changed our view

| Question | Most discriminating evidence | Decision |
|---|---|---|
| Can an observed tactic effect guide the next call? | [C12](experiments/C12.md) A model observing the residual averaged 310 successes. Root plus status averaged 324. A fixed pair reached 447 at more work. [C14](experiments/C14.md) Executing on the residual itself added 96 out of 22,549, only 28 after aesop. | Separate execution from learned information. More feedback features require evidence of new reachable proofs. |
| Can a model reuse a failed trajectory? | [C05](experiments/C05.md) Reversing a failed attempt helped. [C07](experiments/C07.md) Learned waypoint selection trailed the exact intersection control. [C10](experiments/C10.md) The failure also occurs without size shift. | Keep reversal and free meeting checks. No evidence for a learned trajectory reader at this scale. |
| Does tracking a persistent object matter? | [C16](experiments/C16.md) 89.63% vs 45.53% with position features. [C16V](experiments/C16V.md) A* with the same information reaches 95.5% faster. [C18](experiments/C18.md) Summed exact projections reach 489/500 on longer four-strand problems. | The representation is useful. Conventional search and exact subproblems exploit it well. |
| Does this transfer to Mathlib equations? | [C17](experiments/C17.md) Actual variable correspondence vs masking adds 0.013 points. The upper adjusted interval is below the 0.5-point goal. | Do not transfer the braid conclusion to real goals. The test retrains on a different representation with oracle rewrite terms. |
| What should determine verifier spending? | [C14](experiments/C14.md) Counting constants saves 44.16% of raw work and keeps 431/446 exclusive proofs. [C15](experiments/C15.md) Better tail ordering still loses to starting with aesop. [C20](experiments/C20.md) Conditional prediction improves on its own marginals but loses on utility to count bins. | Measure actual allocation and independent proof checking. Cost per action, full coverage, utility at a fixed price and wall time answer different questions. |

## Integrity and scope

[Guard reproduction](experiments/C00R.md) confirmed that losing REPL state could change verified proof counts on a four-theorem diagnostic. The main agent accepted the restart and extraction fixes. [Subsequent audit](../handoff/proposals/2026-12-18_c00_accounting.md) identified reset setup counters. Keep earlier harness results version-specific.

Synthetic proofs are shortest-path tests under reversible axioms. They have explicit structure and known distances. The Mathlib policy screens use source prefixes from the project training split. They measure automation-enabled closure and verifier work. Some analyses reuse the same files. Oracle premises, hindsight mixtures, learned predictions and kernel-verified actions have different roles. No cross-study average or pooled p-value is meaningful. The one upstream dev fixture is for instrumentation only. No Track C result here is a new score on the project locked benchmark.

## Next decisive step

Record setup, retrieval, model, search, verifier and successful recompilation time separately. On paired fresh training goals compare the simplest conditional schedule against the best fixed schedule. Preserve every exclusion. A useful filter must beat a stronger use of the same budget. If it does, test the fixed rule as a baseline for a future open-generator study with log probability, lexical checks, independent retries and a fallback for difficult individual goals. Reuse a learned memory only where measured outcomes demonstrate an information advantage.
