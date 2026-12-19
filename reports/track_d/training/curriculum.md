# D1-E7 · character model and human curriculum

Motivation after E1–E4 and [science handoff d320e68](https://github.com/plumsirawit/learned-variable-recurrence/blob/d320e68/reports/handoff/science_to_engineering/2026-12-19_rtok_pointer.md). Byte models truncate extensively and often invent identifiers. E1 excluded about one quarter of targets as too long. Test a practical student trained for more than one pass on a broader slice of the same rights-screened pool. This changes task representation and coverage. Do not attribute any change relative to E5 to tokenization alone.

**E7a, before running.** Use a train-only character vocabulary with byte fallback for uncovered codepoints. Keep complete actions up to 127 tokens. Context includes at most the last 384 goal tokens, then a separator. Tied embeddings and 320 × 9 dense reference. Train 12,000 updates of 32, two learning rates (0.0003 and 0.001), same seed 17, warmup 600, cosine to 10%. Use BF16 GPU and random weights. Monitor gradients and independently resume. Compare two objectives with the exact same sampled examples, model, input positions and causal logits.

* T · supervise action and EOS only.
* J · joint formal language modeling. Retain the same action loss and add 0.25 × mean next-token goal loss. Exclude padding and the separator from this auxiliary loss. This tests a specific form of formal pretraining mixed with imitation. It does not test broad mathematical pretraining or a staged schedule.

Pick lr by aggregate action NLL on the same E5 calibration goals with short targets, per target character including EOS. Use all four checkpoints for training cost and NLL reporting. For both selected models, evaluate one-shot residual actions and matched candidate ranking using the same E5 panel and grammar. Compare simple fixed automation, lexical ranking and continued action supervision at equal model and data exposure. If there is viable residual coverage, follow with independent seeds and a second, fresh root panel. A change in NLL alone will not trigger scaling.

The model sees every goal during the action objective. The intervention changes only which output positions incur loss and does not add a teacher. Record n-gram and exact duplication limitations, nonpadding exposure, target tokens and total FLOPs. The two objectives need not have equal wall time.

## E7a results

The scratch T model closed five residual problems. All five used simp. Four were missed by the complete lexical pool. J closed a different problem. Fresh, independent prefix compilations confirmed every positive, including all nine successful lexical slots. This is modest evidence for trying multiple draws and a stronger goal-name control. It is insufficient to attribute the improvement to characters because training length, target length and coverage changed from E5.

| Objective | Cal. NLL at 3e-4 / 1e-3 | Ordering 1 / 2 / 4 / 8 | New greedy solves | Unsupported / Lean errors | Tokens | CPU s decode / check |
|---|---|---|---:|---|---:|---|
| T | 0.90105 / 0.75192 | 60 / 62 / 62 / 64 | 5 | 197 / 251 | 20,118 | 2,874 / 552 |
| J | 0.82212 / 0.74601 | 61 / 61 / 62 / 64 | 1 | 221 / 231 | 20,066 | 3,021 / 586 |

Each selected 0.001 on the 10,706 action tokens in the same 362 calibration rows. Rankings include the 59 common successes. Greedy totals are 64 and 60 of 512, respectively. The paired T versus J exact test gives p=0.219 (5 vs 1 discordant). At one retrieval call lexical order reached 63. Neural rescoring added 478 and 465 CPU seconds. The post-automation greedy cost was about 685 CPU seconds per new success for T and 3,607 for J, excluding training, automation and the separate independent recheck. The longer byte run also solved one of T's five.

The goal loss improved the selected calibration score by 0.8% without a corresponding verified advantage. The selected T and J runs ended at action training NLL 0.487 and 0.389. All four runs were stable and each objective's first run restarted at 250 updates. Total GPU occupancy 0.3783 h. The 11,331,200 parameters include 173,760 tied embeddings. Each run used 183,136,416 padded positions, 109,130,544 effective positions, 14,444,919 action targets and approximately 12.45 PFLOP by padded 6ND. Time in loop was 328–330 seconds per fit (331–333k effective positions/s), peak allocation 2.79 GB or less.

88,243 eligible examples of 95,818. The draw audit found 87,161 distinct examples in 384,000 draws. Largest repeat count 17. Exact duplicate pairs were removed before training. Overlapping substrings, template frequency and related proofs within files remain uncontrolled. These results use a reused development panel and one seed. [E8a](cleanup.md) checks a fixed finisher, [E9](diversity.md) tests the expanded pool, and [E10](names.md) probes how much a simple name heuristic explains.
