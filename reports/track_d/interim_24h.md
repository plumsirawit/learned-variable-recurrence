# Track D · First 24 hours on Ribeiro

**20 December 2026 · D0/D1 · Sirawit Pongnakintr, research owner · Codex, engineering**

**Continue scaling the amount and variety of supervision at 11M and 38M. Defer a 100–150M pilot.** The clearest replicated improvement came from dense formal next-token training followed by action imitation. At both widths it improved the number of actions that Lean could apply. The larger pretrained model consistently predicted human actions with lower loss, but the effect on completed proofs changed sign across confirmation seeds. At current throughput the smaller pretrained model delivered more additional proofs per training second. No architectural change is needed to run the next comparison.

## What transferred

We trained a tied-embedding, pre-norm dense Transformer from random initialization using ordinary AdamW, RoPE, SwiGLU, BF16, 512 positions, batch 32. The 11,331,200 and 38,236,160 parameter models share a lossless character representation. Students used only the screened project training pool. The supervised pool has 223,421 eligible pairs, the dense formal stream 16.32M positions. No external weights, teacher examples or competition corpora entered these fits.

[E20](scaling/pretrain.md) selected each width and recipe independently from three rates on seed 17. Seeds 29 and 41 used paired draws. C first predicted 26.21M formal tokens, including repeats. T imitated tactics for the same 1,600 updates. Both then used the same 3,200 supervised updates. The table shows paired seed counts, each on the same 512 Mathlib development roots.

| Model and curriculum | Applicable | Changed open state | Standalone proof | With fixed follow-up | Extra over 74 controls |
|---|---:|---:|---:|---:|---:|
| 11M T | 40 / 23 | 27 / 18 | 6 / 4 | 12 / 7 | 0 / 1 |
| 11M C | 74 / 44 | 56 / 36 | 14 / 6 | 26 / 12 | 5 / 1 |
| 38M T | 36 / 31 | 24 / 23 | 8 / 6 | 14 / 11 | 2 / 2 |
| 38M C | 82 / 55 | 67 / 44 | 12 / 8 | 24 / 18 | 6 / 2 |

The proof columns exclude declaration-name references. The last two include a common deterministic finisher. Proof credit requires two cold Lean verifications on the original statement. Application includes independently checked open states. A changed state may be harder than the original goal. Both pretrained policies made additional contributions to automation, but they were small. At the larger width the extra count increased by one per seed. The larger-minus-smaller strict proof intervals were [−2.4, 1.4] and [−.4, 2.8] percentage points. These are paired file-bootstrap intervals within seed. Two seeds and repeated development use limit the inference.

* **Data and objective.** [E19](training/density.md) isolated two effects. Keeping formal inputs and reducing the supervised targets to action-like counts reduced applicable actions by 40 / 31. Repeating one quarter of the formal source at the same dense target count lost 15 / 20. The [E17 complete-body and kernel-premise mixture](training/recipes.md) did not establish a comparable benefit. A curriculum with richer targets merits testing before more architectural changes.
* **Optimization.** At 38M C, .0003 led .001 on calibration. Seed 29 at .001 nevertheless solved five more sites overall, four fewer outside controls. Final residual output RMS was 13.36 versus 1.36. [Activation, clipping and relative update measurements](scaling/pretrain.tsv) motivate the [width adjustment](scaling/width.md), which retains the standard AdamW comparison. This is a partial μP-style control with depth changes.
* **Compute.** At matched data the two 38M C fits cost 659 training seconds for eight additional proof occurrences versus 288 seconds for six at 11M. The estimates of 82 versus 48 seconds per extra exclude inference and replay. In [E14d](scaling/sampling.md) the larger action-only model had weak eight-slot gains at matched data. Shortening its schedule to approximately match 6ND lost 10–13 solves. Equal training shapes across sizes still imply very different FLOPs.
* **Self-improvement.** [E15](training/novel.md) generated 24,576 attempts across three policies on 8,192 training roots. Only 16 new sites remained beyond human actions, identifier simplification and four fixed tactics. Thirteen came from the teacher. Defer RL and extra rollout expenditure until verified alternative actions have materially higher yield.

### Prospective check on 512 more sites

[E27](scaling/prospective.md) finished during report preparation. All 173 source files had appeared earlier, but the theorem sites were new to Track D. C increased applicability by 27 / 20 at 11M and 27 / 29 at 38M. All four file intervals excluded zero. The larger pretrained student solved 21 / 18 with the finisher versus 17 / 13 at 11M. Both width intervals included zero. The new automation union covered 75. Outside it, the larger model added 2 / 1 versus 1 / 1 for the smaller one. These results support the curriculum choice and leave the cost-benefit case for more capacity open.

## D0 · Kimina inference

The [Distill](https://huggingface.co/project-numina/Kimina-Prover-Distill-0.6B/blob/332e8a5259d1bdfda19d7c7f339f30804813cd3a/README.md) and [RL](https://huggingface.co/project-numina/Kimina-Prover-RL-0.6B/blob/43bb4da0e81cc9660057ced0025056eb031c6039/README.md) cards report MiniF2F-test pass@32 of 68.85% and 71.30%. The [protocol audit](baselines/kimina.md) leaves original release settings unresolved. Our numbers concern local inference on all 244 **Valid** statements. Neither the locked benchmark nor the original training process was reproduced.

| Measurement | Distill | RL |
|---|---:|---:|
| Original restricted local first draw | 79 | 87 |
| Same draw after post hoc grammar review | 95 | 104 |
| Two new prospective draws alone | 105 | 114 |
| All three draws with revised verifier | 117 | 127 |
| All three plus automation | 136 | 140 |
| Generated tokens, three draws | 2,040,342 | 1,898,016 |

Automation alone verified 94. The third draw added seven and five sites to the previous model-plus-automation unions. [Four-slot evaluation](baselines/four.md) is in progress. [Matched cutoff analysis](baselines/cutoffs.md) favored restarting RL after truncation over continuing the same response at both equal time and comparable generation budget. Never reuse selected cutoff draws as uniform attempts.

## Data and verification

* [Source acquisition](datasets/external.md) pinned 184.3 MB of representative upstream assets. The owner's configured remote now reads private manifests. No whole archive was copied. The local proto checker uses isolated, non-root offline containers, preserving both source and local environment identities.
* [E18](datasets/port_pilot.md) confirmed 151 of 256 screened candidate ports using a second frontend. [E26](datasets/tau_order.md) confirmed all 361 requested named theorems from 84 filtered Order modules twice. Their 154,228 normalized code positions are under 1% of the existing formal stream. Keep all external examples quarantined. Screening cannot exclude semantic equivalents against inaccessible protected sets. No PutnamBench contents or Track C reserves were opened.
* [E25](scaling/lean_throughput.md) brought a full identifier replay from 1,147 to 148 seconds using 54 workers and larger submission batches. All 1,945 outcomes agreed, including one timeout. CPU cost rose 9%. The calibration sweep had at least 220 GiB of available memory. Additional hardware threads slowed that sweep. [E24](scaling/restarts.md) controls alone add three theorem sites from second states to the earlier union of 74.

## Next decisions

1. Finish the independently selected width adjustment and the fourth Kimina draw. Compare matched independent restarts, model mixtures and a second-state branch at equal unique Lean calls. Preserve the proof verifier and inexpensive identifier and skip controls.
2. [E23](scaling/joint.md) pairs both widths and seeds at 104.86M dense training positions before identical supervised tails. Use repeated source, a 16.32M mixed subset and a 48.97M mixed pool. Mixed pools exclude exact visible supervised prompts. These are new representations of existing mathematics. Decide on the longer compute-matched 11M fit after inspecting whether learning is still progressing.
3. [Future pilot](scaling/pilot_assessment.md) requires a repeatable marginal benefit, stable real checkpoint recovery, distinct data supply, and renewed permission. Winning outright against automation is unnecessary. If justified, budget a 113.69M candidate, ordinary AdamW, 100–125M distinct positions, 250M dense predictions then 12,000 supervised updates and two seeds against a matched 38M control. Allow roughly 7–11 exclusive GPU-hours before an additional compute-matched extension. [Corpus and verification estimate](datasets/next_cycle.md) is separate. No larger model has been instantiated.

## Resource accounting

At **02:42 UTC**, 44 completed Track D tickets in the common usage log and [ledger](ledger.tsv) agreed at **13.2805 exclusive GPU-hours**. D0 accounted for 6.5651, the cumulative size investigation for 5.6878 of 12 and other engineering for 1.0276. E21b confirmation had just begun and is excluded. Track D held the GPU for about 55% of elapsed time across the first day. Science held approximately 10.32 hours before moving to Swart. This measures exclusive ownership. No shared training benchmark was counted. The ledger contains approximately 192.5 measured CPU hours. That excludes missing timings, host Docker workloads beyond client accounting and routine development.

The owner lifted the CPU and RAM limits after science moved. Keep the common lock, process checks and shared stop controls. Allow roughly 1.25 more D0 hours for the fourth draws, up to .25 hours for width confirmation, up to one hour for E24 and about 1.6–2.1 hours for E23 main, with separate CPU evaluation. Reassess before any extension. These estimates create no reservation. The current D0/D1 cycle ends **22 December at 02:44 UTC**. No advance to 100–150M, test opening, public release or additional machine is authorized.
