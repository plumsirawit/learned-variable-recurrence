# Track C · Euler · 19 December 2026

**Exploration closed.** Branch track-c-euler from 8053b2c incorporates main through 7e42a38. The proposed delta is confined to Track C code, reports and four handoff notes. [Final integration and reopening conditions](INTEGRATION.md) · [Owner decision](OPERATIONS.md#owner-closure-decision--19-december-2026)

[First cycle](first_cycle.md) · [Assessment](assessment.md) · [literature audit](literature/audit.md) · [ranked roadmap](ROADMAP.md) · [ledger](ledger.tsv) · [run instructions](../../track_c/README.md)

**Source audit complete.** [C00P](experiments/C00P.md) found that a name match and a locally certified goal can include a nested proof in a statement or structure. C14b survives conservative exclusions. C13 is sensitive to exclusions. C19 still misses recall.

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

- [C16](experiments/C16.md) transported crossing identity solves 89.63% vs 45.53% position and 75% greedy symbolic at n15 d20. [C16V](experiments/C16V.md) confirmed all 3,000 decisions and 2,373 distinct Lean proofs. A* solved 955 vs 896.3 per thousand in less time. Keep this as a synthetic representation result only.
- New upstream [setup accounting note](../handoff/proposals/2026-12-18_c00_accounting.md) reproduces per-search erasure of initial setup costs and unavailable file counters. No production code changes on this branch.

- [C14](experiments/C14.md) fixed count cutoff passes replication at 44.16% savings and 431/446 exclusive solves. Keeping the simplified goal gains 0.426 pp, below threshold. [C19](hypotheses/C19.md) freezes live validation on sparse files.

- [C15](experiments/C15.md) cost supervision improves area over success alone but a linear head leads and the static portfolio beats both at half of final work.
- [C18](experiments/C18.md) three-strand projections solve 500/500 B+5 and 489/500 B+4 at 320 expansions. Neural sibling ordering costs ~3× with little extra coverage.

- [C17](experiments/C17.md) matching variables on Mathlib adds 0.013 pp vs masking. No transfer on this representation.
- [C20](experiments/C20.md) conditional head beats its own marginal predictions, loses to the simple count rule and to a larger linear model. Exploratory reuse of C14.

- [C19](experiments/C19.md) 54.97% policy heartbeat savings, but only 54/59 verified exclusive proofs retained and two clean prefix failures. Underpowered. No production filter.
- Main accepted per-file setup logging in b692988. Guarded retry and exception records survived the independent mock tests.

- [C21](experiments/C21.md) failed its original gate at 823/832. Nine missing-field errors came from four structure declarations. Under C00P all 806 retained claims recompiled. The table solved 293/3,661 versus 233.10 expected at equal policy heartbeats, 270.47 at equal combined time and 326 for more expensive unrestricted aesop.

- [C00S](experiments/C00S.md) checked outer theorem syntax on 45 old files. It caught all six known wrong starts. All 150 observed sites retained by the broad screen matched. Ten additional direct sites were conservatively excluded.

## Integration handoff

The train-only pilot logged 896 slots and 875 executed calls. All 19 closing occurrences verified. Three of 128 declarations lacked v2 prefix handles. Regression 25331747 passed the Track C suite and 32 upstream tests. All Track C jobs finished.

Claude [accepted the comparator in principle](../handoff/reviews/2026-12-19_c21_control.md). Use the [CPU runbook](../../track_c/README.md#final-integration--128-declarations-cpu-only) to review instrumentation. The check uses only project-train declarations. Keep all 501 reserved files and locked evaluations untouched. The historical roadmap is archived. No architecture met the criteria for GPU graduation. No autonomous follow-up is authorized.
