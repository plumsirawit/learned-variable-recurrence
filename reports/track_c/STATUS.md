# Track C · Euler · 18 December 2026

Branch track-c-euler from 8053b2c. Upstream reviewed through b2396a5. Only Track C experiments, reports and handoff requests changed.

[Assessment](assessment.md) · [literature audit](literature/audit.md) · [ranked roadmap](ROADMAP.md) · [ledger](ledger.tsv) · [run instructions](../../track_c/README.md)

## Results

- [C00](experiments/C00.md) reproduced omitted closing actions and a restart hazard in a simulated REPL. [Ribeiro request](../handoff/proposals/2026-12-18_c00_repl.md) asks for cheap instrumentation before another training set.
- [C01](experiments/C01.md) simplification feedback gains 0.24 points on imported Lean declarations, loses 0.14 on named source matches and loses to two complementary root actions. Initial run invalidated by [private helper rejection](hypotheses/C01R.md). Corrected data only in reports.
- [C02](experiments/C02.md) even perfect sorting saves ≤1.38% on the full menu if every failure exhausts it. [C04](experiments/C04.md) adding failed-call costs saves 0.25% vs goal alone, at lower recall. The size control warrants replication.
- [C03](experiments/C03.md) confidence switching loses 10 points to two independent directions on distance-16 braids.
- [C05](experiments/C05.md) exchanging endpoints after a failure beats other single-model retries 61.37 to 55.43% at length 13 and 42.60 to 37.93% at length 14. Lean checked 4,345 synthetic paths. This is a search result.
- [C06](experiments/C06.md) the library transfer probe solves 45 vs 31 of 3,093 equations but spends 2.68× the verifier work, missing both gates.
- [C07](experiments/C07.md) learned checkpoint selection on a failed path solves 43.17% vs 43.60% for a reverse attempt with exact joins. The nondeployable oracle reaches 59.87%. No evidence yet of a scalable learned memory advantage.
- [C09S](experiments/C09S.md) on the Lean source subset, the fixed pair solves 1,108 vs 1,049.7 for joint prediction. A learned comparison needs a matched work axis as well.
- [C10](experiments/C10.md) the checkpoint reader also loses within distribution. Two extra retries recover 41.8% of the length-15 oracle gap for 1.64× the scoring work.
- [C08](experiments/C08.md) sampled actual Mathlib training files. 990/1,024 complete, 22,249 unique proof starts. Size-model savings of 53.6% at 88.9% exclusive recall fail. A simple count control saves 40.3% at 61/63 exclusive recall.
- [C09](experiments/C09.md) rfl then grind captures 154/155 reachable internal holdout proofs. [C11](experiments/C11.md) none of five neural operating points beat the randomized static envelope at matched work. [Source comparison](experiments/C11S.md).
- Ribeiro accepted C00 in 1fc45e4. [Additional checks](../handoff/proposals/2026-12-18_c00_followup.md) identify a possible mixed-epoch prefix builder and missing extraction fields. A four-line public dev fixture is used only for harness diagnosis. No locked test or project dev results used in architectural comparisons.

- Main accepted the follow-up in b2396a5. Guarded setup now retries an interrupted file transaction. Failure extraction carries declaration line, kind and sequence checks. Older unguarded runs remain separate.
- [C12](experiments/C12.md) observed effects lose to status alone. Keeping simp before grind gains 28 and loses zero, short of the 30 discordances required.
- [C13](experiments/C13.md) the count rule saves 47.03% of raw heartbeats at 95.31% exclusive recall. The lower bound 89.63% fails the 90% floor.

## Current work

[C14](hypotheses/C14.md) replicates these two signals on the next disjoint train files, Slurm 25316757. No threshold changes or pooling. No GPU recommendation.

All four smoke files passed. 975 main files remain in the eligible population. C14 analysis 25316948 and [C15](hypotheses/C15.md) yield ranking 25317073 depend on the same collection. The latter estimates expected success per unit cost on C12 survivors of rfl and grind. Treat these reports as correlated. [Setup accounting note](../handoff/proposals/2026-12-18_c00_accounting.md) sent via Git.

[C16](hypotheses/C16.md) tests whether transporting persistent crossing identities improves proof policy extrapolation over position-based features and an explicit inversion rule. Smoke 25317306 and conditional grid 25317329. The length-five transport, parity and bound checks passed locally.

[C16 results](experiments/C16.md) passed on B+4. Transported crossing identity gives 89.63% vs position 45.53% and symbolic 75.00% at n15 d20. The cheap symbolic rule merits a stronger search control. No direct evidence yet for transfer or learned alignment.

[C16V](hypotheses/C16V.md) job 25317928 compares a conventional A* solver and checks primary E certificates. [C17](hypotheses/C17.md) tests the alignment principle on Mathlib equations with oracle rewrite terms. Toy Lean test passed. Collection 25318113.

[C16V audit](experiments/C16V.md) compiled 2,373 distinct Lean paths. A* reaches 955 vs 896.3 in less CPU wall time. Preserve C16 only as a representation result. C17 smoke 4/4 successful, 7,943 planned sites, analysis 25318200.
