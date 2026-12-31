# Acquisition priorities under the corrected formal representation

[Current supply](SYNTAX.md) · [All 30 directories](supply6.json) · [Additional trace evidence](chain6.json) · [Additional replay](actions6.json) · [Ledger](../ledger.tsv)

## What can be learned from the same tasks

Of 15,074 whole proofs, 7,611 start with a tactic block and 7,463 have other forms. There are 12,034 distinct answer token sequences. The largest group repeats one exact proof on 1,113 tasks. Retaining a single occurrence for every exact answer would discard 3,040 tasks while saving just 13,253 of 521,471 answer positions. Keep the distinct statements. Of the answer positions, 16,895 are covered by recurring 32-token windows within or between answers and 1,368 by matches to dense material. These two measures overlap. Windows never cross record or prompt boundaries.

The 6,844 complete tactic chains provide 14,818 observed steps, including 3,398 one-step proofs. There are 1,529 different ordered lists of top-level syntax kinds and 5,564 distinct normalized final actions. Neither statistic estimates independent proof strategies. The other 767 tactic parents retain their whole-proof status. No imputation for missing actions. All 3,446 multi-step chains have matched goal displays and counts with answers withheld at all 11,420 recorded boundaries. These are observations, not extra examples in the candidate.

To update [v5 observations](EXTENSION.md), examine the 32 corrected and 243 additional proofs. Among 131 with tactic blocks, 108 yielded complete chains and 23 failed the trace filter. Four equivalent extractions, two before and two after strengthening prior receipt binding, gave the same chain digest. The added 48 multi-step chains provided 162 matched prefixes with sequential and cold checks. Previously recorded actions are counted only on identical proof bytes, context, chain and parent identity. Goal displays and diagnostics remain private. No instructor text, retrieval, grades or generated solutions.

## Where the current supply is thin

| Mathlib directory | Dense content | Whole proofs | Whole answer tokens | Multi-step proofs | Multi-step actions |
|---|---:|---:|---:|---:|---:|
| Algebra | 418,880 | 2,734 | 73,232 | 454 | 1,381 |
| Analysis | 376,959 | 1,903 | 85,878 | 555 | 1,981 |
| MeasureTheory | 271,226 | 148 | 10,112 | 55 | 202 |
| Data | 237,852 | 1,304 | 27,155 | 202 | 580 |
| NumberTheory | 78,736 | 610 | 32,804 | 204 | 772 |
| Geometry | 69,440 | 457 | 19,953 | 151 | 437 |
| Combinatorics | 47,843 | 557 | 17,356 | 127 | 399 |
| FieldTheory | 32,074 | 10 | 714 | 6 | 29 |
| RepresentationTheory | 26,446 | 7 | 257 | 2 | 5 |
| Logic | 3,577 | 236 | 3,748 | 21 | 60 |

Directories are proxies and role splits affect these counts. The objective is broader useful coverage, not equal directory sizes. Prioritize the current Init and Batteries audit inventory, then additional original developments with checked premises, elementary number theory, finite combinatorics, geometry and algebraic field examples. For proof demonstrations prefer varied multi-step reasoning and independent checked alternatives on known positive targets above repeated short closures. Preserve dense source candidates separately even when proof portability fails.

**Next measurement request.** Report the first 100 distinct eligible types per available priority area or the full smaller inventory. Report median and total body bytes, project-only and stricter matches, distinct proof bodies, support changes, complete chains, source grants, costs and exclusions. Use larger disjoint batches only when incremental yield justifies them. The 100-case slices are reporting units. They do not grant independent clearance or require that many records for a decision. Never expand an already frozen audit batch.

**Scale.** The 3,100,521 predictions per pass are 0.0674, 0.0245 and 0.0031 positions per parameter for 46M, 126.64M and 1B respectively. The ratio is a supply diagnostic only. At 98,304 predictions per update, one, two and four exposures give 32, 64 and 128 updates if each tail is retained separately. Repetition creates no new statements. The prior 126M supervised trajectory clipped on every update. Require a separately authorized matched experiment, fixed optimizer schedule, disjoint development families and Lean outcomes before adopting any repetition budget. No model proposal under this audit.

## Interface and reproduction

The [producer](https://github.com/plumsirawit/proto-lean-corpus/blob/37c37c7/docs/track_e/PROFILES.md) reports complete outer assignment checks for 3,431 linked records. On its host, both representations give 3,374 exact classes for 3,420 strict records. [Local synthetic controls](type_control.json) match the public constant digest. Changing only binder and universe names preserves the type. Binder visibility and literal changes were distinguished. No real producer statement was received or compared. No inference of clearance from this bridge. Keep the 11 lower-confidence members for context only.

Use the current private evidence and [runbook](RUNBOOK.md). Run the first three commands once against empty destinations. The two final checks read existing receipts. Compare to the linked counts. No new agent, model or benchmark access.

```bash
python -m track_d2.current_actions syntax_trace_c
python -m track_d2.current_actions syntax_trace_d
python -m track_d2.current_actions replay
python -m track_d2.current_supply
python -m track_d2.type_control
```
