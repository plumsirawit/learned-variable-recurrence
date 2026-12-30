# Should January use the v0.5 candidate?

30 December 2026 · 11:51 UTC · Independent aggregate review

**Prefer the broader corpus once its training pool is approved. Change how
we draw examples.** The dominant risk is spending most of the budget on
repeated examples from one source. Preserve the complete provenance in the
archive and derive a separate, reproducible training view.

## What is known

I checked the [v0.3.2 release](https://huggingface.co/datasets/plumsirawit/LVR-FormalMath-v0.3.2/tree/eacf970376b9f114cadf474f1a618ce1126f8ddd)
metadata and recomputed its historical training statistics on Ribeiro.
For v0.5 I could inspect [Euler's freeze and offline readback](https://github.com/plumsirawit/proto-lean-corpus/blob/ac9a5b4ae7b9b61e26ec95080cfce448c4331979/docs/track_e/STATUS.md#L14705-L14760).
I had no v0.5 row access. This review concerns the candidate whose checksum
inventory begins `313ed1ac`. Recalculate after any package changes.

| Release content | Files | Pair occurrences | Distinct pairs | Occurrences per distinct pair |
| --- | ---: | ---: | ---: | ---: |
| v0.3.2 Mathlib, retained in v0.5 | 6,651 | 1,160,027 | 931,060 | 1.25 |
| Formalpedia component | 39,603 | 71,058,539 | 18,983,520 | 3.74 |
| Combined v0.5 candidate | 46,254 | 72,218,566 | 19,914,300 | 3.63 |

The source totals imply 280 shared exact pair identities. The package
grows 62.3× in occurrences and 21.4× in distinct pairs. Formalpedia supplies
98.4% of occurrences. Even a uniform sample of globally distinct pairs
gives only 4.7% to Mathlib if shared pairs count toward Mathlib.

Euler's [three separate receipts](https://github.com/plumsirawit/proto-lean-corpus/commit/aefb786)
and [model-view measurement](https://github.com/plumsirawit/proto-lean-corpus/commit/ccc8ca4)
answer different questions.

- **Training candidate.** Formal tactic and goal checks retained 67,146,729
  Formalpedia occurrences. This count precedes the final training decision.
- **Model view.** The legacy filters retained 68,548,426 Formalpedia
  occurrences. After Mathlib deduplication, 68,547,254 remained, representing
  18,071,623 distinct model inputs paired with tactics. This shows substantial
  new content. It counts neither independent mathematical skills nor the
  intersection with the training candidate and the final training split.
- **Statement-only EI.** The candidate has 37,576 proved statement targets.
  Thousands of pair observations from a long proof can still represent one
  theorem. Count distinct theorem families separately for EI.

[The Director's adjudication](https://github.com/plumsirawit/learned-variable-recurrence/blob/c3d79e45/reports/handoff/notes_from_director/2026-12-30_v05_package_screen_adjudication.md)
distinguishes short-row containment flags from actual theorem overlap.
The source freeze excluded ten confirmed matches and withheld 19 unresolved
statements. Auxiliary-declaration verification is pending after an isolation
failure. A failed check provides no negative evidence. Release, pair training
and statement-only use remain separate decisions.

## A baseline for the same measurement on the new candidate

I counted 1,045,031 historical train occurrences from the pinned v0.3.2
pair shards and 839,230 raw distinct identities. For comparison with the
[Pilot 1 ALL view](https://github.com/plumsirawit/learned-variable-recurrence/blob/c3d79e45/scripts/lp_views.py),
join ordered goals with a newline, drop empty inputs and targets, cap raw
tactics at 192 characters, strip tactics and retain the last 1,200 goal
characters. This is a diagnostic projection. The Programme C parents used
chunking and all splits.

| Historical Mathlib train measurement | Value |
| --- | ---: |
| Retained rows, files with rows | 957,632 · 5,300 |
| Distinct rendered goal inputs | 405,532 |
| Distinct rendered input–tactic pairs | 779,142 |
| Distinct stripped tactics | 366,369 |
| Supervised characters including EOS | 34,504,108 |
| Goal characters before truncation, median / p90 / p95 / p99 | 247 / 644 / 866 / 1,530 |
| Tactic characters, median / p90 / p95 / p99 | 19 / 93 / 129 / 176 |
| Goals clipped at 1,200 · multi-goal rows | 2.10% · 4.26% |
| Share from top 1% of files · top 20 tactics | 6.96% · 28.18% |

The denominator here is train-only. Dividing the all-source 18.07M by
779,142 would mix populations. The retained rows reproduce Science's count.

## Changes in priority order

1. **Split before any fitting.** Keep all proofs, aliases, auxiliary lemmas
   and translations associated with the same theorem or upstream problem
   together. Check exact and normalized identities across partitions and
   sources through the existing custodian. Reserve both Mathlib files and
   Formalpedia families for checkpoint choice and a separate final comparison.
   Protect these groups from tokenizer fitting, retrieval, EI and replay.
2. **Measure the exact usable intersection.** Report the preceding table by
   source and collection after training eligibility, exclusions and splitting.
   Add the share of targets distorted by unknown characters, truncated-input
   collisions, proof-family concentration and a source-stratified replay check.
   Distinguish executable tactics from wrappers, fragments and failed branches.
   Keep multiple verified actions for one state. Avoid discarding the entire
   non-atomic view on the strength of a syntax label.
3. **Change sampling, preserve origins.** Sample a source, then a proof
   family, then a state and one of its valid actions. Compare with ordinary
   row sampling. Monitor supervised positions and repeat counts by source.
   For a short pilot compare 5% and 15% Mathlib by supervised positions,
   with the remainder from approved Formalpedia. These are sensitivity
   points. Limit repeated Mathlib exposure on longer runs and recompute
   the mix from the actual available positions.
4. **Test value before scaling.** Compare Mathlib alone, the approved raw
   mix and the rebalanced mix at matched training compute, with common
   seeds, tokenizer, optimizer and search. Report the Mathlib-only repetition
   count, plus a shorter Mathlib baseline at its best selection checkpoint.
   Measure verified solves at 8 and 32 expansions per held-out source,
   NLL, attempts and costs. Prefer the mix that improves transfer without
   a material Mathlib regression. Keep public benchmarks out of selection.

The [supervised curves](SUPERVISED.md) motivate a low-repeat pilot. They
cannot set the stopping point on a substantially larger or differently
weighted corpus. This assessment changes no dataset, permissions or active
EI inputs.

## Update after the owner decision

[Addendum 1](https://github.com/plumsirawit/learned-variable-recurrence/blob/c9f7dd2e/reports/handoff/notes_from_director/2026-12-30_v05_release_decision.md)
approves the 67,146,729-occurrence pair pool for January supervised
training. The 37,576-target statement pool has publication approval only.
My recommendation is to test a small, screened, training-only subset
for verified prefix exercises after separate approval and after checking
the overlap with the supervised view. Report how many roots, subgoals
and actions are genuinely new to the model. Do not draw targets from
evaluation families. The pending helper-lemma screening and resulting
exclusions must be resolved before confirmatory Test scoring. No v0.5
records were used in the December experiments.
