# Track C · Euler · 18 December 2026

Branch track-c-euler from 8053b2c. Upstream reviewed through cccd8da. Only Track C experiments, reports and a handoff request changed.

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

## Current work

[C08](hypotheses/C08.md) source prefixes of Mathlib v4.37.0-rc2. The shared-storage cold import was stopped after node-local validation succeeded. Job 25310842 at fd55016 passed all 47 observers in four files before starting 1,024 fresh files with 23,121 planned sites. No fallback or replacement. Dependent routing 25311760 and [C09](hypotheses/C09.md) 25311779, then [C11](hypotheses/C11.md) 25311957. C11S 25311955 on the smaller C01S population. Check existing jobs before resuming. Review the output digests and attrition before interpreting. No GPU recommendation. No production dev or locked test used.
