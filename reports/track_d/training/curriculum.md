# D1-E7 · character model and human curriculum

Motivation after E1–E4 and [science handoff d320e68](https://github.com/plumsirawit/learned-variable-recurrence/blob/d320e68/reports/handoff/science_to_engineering/2026-12-19_rtok_pointer.md). Byte models truncate extensively and often invent identifiers. E1 excluded about one quarter of targets as too long. Test a practical student trained for more than one pass on a broader slice of the same rights-screened pool. This changes task representation and coverage. Do not attribute any change relative to E5 to tokenization alone.

**E7a, before running.** Use a train-only character vocabulary with byte fallback for uncovered codepoints. Keep complete actions up to 127 tokens. Context includes at most the last 384 goal tokens, then a separator. Tied embeddings and 320 × 9 dense reference. Train 12,000 updates of 32, two learning rates (0.0003 and 0.001), same seed 17, warmup 600, cosine to 10%. Use BF16 GPU and random weights. Monitor gradients and independently resume. Compare two objectives with the exact same sampled examples, model, input positions and causal logits.

* T · supervise action and EOS only.
* J · joint formal language modeling. Retain the same action loss and add 0.25 × mean next-token goal loss. Exclude padding and the separator from this auxiliary loss. This tests a specific form of formal pretraining mixed with imitation. It does not test broad mathematical pretraining or a staged schedule.

Pick lr by aggregate action NLL on the same E5 calibration goals with short targets, per target character including EOS. Use all four checkpoints for training cost and NLL reporting. For both selected models, evaluate one-shot residual actions and matched candidate ranking using the same E5 panel and grammar. Compare simple fixed automation, lexical ranking and continued action supervision at equal model and data exposure. If there is viable residual coverage, follow with independent seeds and a second, fresh root panel. A change in NLL alone will not trigger scaling.

The model sees every goal during the action objective. The intervention changes only which output positions incur loss and does not add a teacher. Record n-gram and exact duplication limitations, nonpadding exposure, target tokens and total FLOPs. The two objectives need not have equal wall time.
