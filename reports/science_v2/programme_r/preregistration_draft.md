# Programme R · Deep recurrence, compression and distillation

**Parked research proposal · 23 December 2026 · Do not start**

Plum has reserved this question for possible future LVR Science work. There is no start date, assignee, allocation or authorization for preparation, pilots, data collection, teacher use, training, scoring, deployment or release. Reopening requires an explicit owner decision. This draft leaves the [December milestones](../../handoff/notes_from_director/2026-12-22_december_milestones.md), Programme C and every other active or parked study unchanged.

## What would make deep recurrence useful?

Can a small set of weights, applied many times, reproduce a much larger model's behavior at a comparable computational cost? A scientist might accept a long wait per answer if a model fits on one local GPU and can process many independent problems overnight.

Plum's limiting example is a hypothetical **10 trillion parameter teacher → 100 million parameter student**. That is a 100,000-fold difference in stored parameters. At two bytes per parameter the raw weights occupy 20 TB and 200 MB respectively. This thought experiment sets a direction. It supplies neither a target effect for a pilot nor evidence of equivalent capability. A compact rule may be reusable across thousands of problems. Extra iterations cannot recover arbitrary independent facts absent from the weights, input and permitted external memory.

Three claims require separate evidence.

1. **Compression from training at depth.** At a fixed training and inference budget, a recurrent student retains task quality with fewer unique parameters.
2. **Distillation.** Given the same teacher supervision, a deep recurrent student retains more teacher capability than a comparably small dense student. A model that trains well from scratch may still fail this test.
3. **Local usefulness.** The student fits a specified device at the required context and batch size and completes useful work within a time and energy budget. A smaller checkpoint alone establishes only a storage gain.

## What the earlier studies tell us

- On [braid rewriting](../../v2D2_conclusions.md), six passes with 1.95M parameters and a 6.83M dense stack both executed 14 blocks. The policy found shortest proofs in 78.2% and 77.3% of the specified deep cases. On [pancake sorting](../../v2D1_conclusions.md) the shallow baseline also matched the larger stack. Include it to detect a task where additional depth buys little.
- On the exposed 710-goal Lean development panel, [R-LN at three passes](../rln_search_report.md) averaged 132.75 verified solves versus 133.75 for D8 and 132.25 for D4. These small differences cannot establish an advantage or reliable equivalence.
- [Lean depth diagnostics](../lean_rln_stage1_report.md) found worse prediction loss at twelve passes after training with at most six. This motivates training at the tested depth. [Programme D](../programme_d/specifications.md) changes how the state is updated. Keep higher-order memory, hierarchical controllers, adaptive halting and intuition modules outside the primary comparison.

## R0–R2 · Train the depth being tested

Use a GPT-like dense stack and the [R-LN reference](../programme_c/reference.md). Each recurrent model applies one input block, a shared two-block core with carried-state normalization $r$ times, and one output block. The model stores four distinct blocks and executes $A=2+2r$. With equal block shapes the idealized block-weight ratio against an untied stack is $A/4$. At 100 passes this is 50.5×. The ratio excludes embeddings and does not predict task performance.

**Primary comparison.** Train D8, R-LN at 3 passes and R-LN at 100 passes from independent random initializations paired by seed and data order. Each recurrent arm trains and evaluates at its own fixed depth. Keep a secondary ladder $r\in\{1,3,6,12,25,50,100\}$ to locate changes in quality. Record extrapolating a single checkpoint to other depths as a separate diagnostic.

| Illustrative arm | Width | FFN | Executed blocks | Unique parameters | Estimated training MFLOP per position |
| --- | ---: | ---: | ---: | ---: | ---: |
| D8 | 640 | 2,816 | 8 | 42.29M | 290.0 |
| R-LN, 3 passes | 640 | 2,816 | 8 | 21.29M | 290.0 |
| R-LN, 100 passes | 96 | 448 | 202 | 0.539M | 288.2 |

These are design estimates using the historical vocabulary of 437 symbols, length 512 and $6[A(4d^2+2df)+Vd]+14ATd$ from the reference approximation. The narrow arm needs different head geometry, provisionally two heads of width 48. At length 1,394 the same estimate becomes 353 versus 528 MFLOP per position for D8 and the deep arm. A match at one length will not suffice.

**Controls.** Profile the actual length distribution before freezing widths. Match total training FLOPs and data exposure, then measure inference separately. At a fixed width and executed depth compare shared and untied cores with the same normalization placements wherever affordable. Include a shallow dense student at the same storage budget and let it spend spare inference compute on independent attempts. Report width, head geometry and optimization changes explicitly. If the deep untied control is infeasible, limit the causal claim to depths where it exists.

**R0** would check gradients, memory, precision, update magnitudes and failure across seeds. Keep full backpropagation as the reference where feasible. Account for recomputation and label truncated gradients or depth curricula separately. **R1** would use verifiable algorithmic tasks of varying difficulty, including longer held-out compositions. **R2** would test formal Lean tactic prediction. Stop at a documented feasibility failure if a configuration cannot train within the agreed limits. Preserve failed seeds and costs.

## R3–R5 · Proof search and scaling

**R3** would measure paired full-file Lean solves on independent theorem families. Compare equal end-to-end time per theorem and separately equal search expansions and model FLOPs. Record rejected attempts, timeouts, verifier cost, throughput and failures. The existing 710 panel is diagnostic only. Keep formal-only inputs, screening, provenance, training eligibility, scoring authority and redistribution review separate. This proposal grants no data access.

**R4** would repeat the comparisons at successive compute budgets. Plot the smallest stored model meeting the quality floor against both training cost and inference cost. Use the smallest qualifying dense baseline for a compression claim. **R5** would examine interactions with Programme D only after separate approval and a stable plain recurrence baseline. A gain from a modified operator belongs to that configuration.

## Separate extension · Distillation beyond Lean

Start with a modest, reproducible teacher that demonstrably outperforms the small dense baseline on a disjoint calibration set. Freeze the teacher, tokenizer, training prompts, target generation, decoding and teacher budget. Use only models and outputs with appropriate permissions. Keep general-language experiments in a separate lineage from formal-only LVR-Prover.

| Student architecture | Ordinary targets | Same targets plus teacher supervision |
| --- | --- | --- |
| Small dense | Dense baseline | Standard distillation baseline |
| Shallow recurrent | Three-pass baseline | Three-pass distillation |
| Deep recurrent | Trained at target depth | Deep distillation |

Pair students by stored bytes within each comparison. Also compare the best dense student under the same inference budget. Match student training compute and data where feasible, disclosing tradeoffs. Use the same frozen teacher outputs for all distilled arms. With shared vocabulary, a proposed objective combines ordinary cross-entropy and temperature-scaled KL from teacher to student. Treat sequence imitation, copied teacher weights, layer-specific adapters and retrieval as separate variants. Count teacher generation, auxiliary weights, indexes and caches.

For a higher-is-better quality score, compare each student's gain from distillation. The difference between the deep student's gain and the dense student's gain tests whether recurrence made teacher supervision more useful. Report absolute quality and teacher agreement as well. A student can copy a teacher's mistakes.

Separate held-out algorithmic composition, executable scientific calculations, general language tasks and closed-book factual recall. One controlled test would vary the number of independent random associations while holding rule complexity fixed. Another would vary the number of rule applications while holding the rule set fixed. This distinguishes capacity for stored information from repeated computation. Report per-domain gaps and out-of-distribution failures. Success on one suite cannot justify a claim of general teacher equivalence.

## Separate extension · Running on a local GPU

Use one declared device, precision, context length distribution and software stack. Compare dense, recurrent and quantized baselines under the same memory ceiling. Report weight bytes, peak device and host memory, key/value cache, workspace, offloading and energy per accepted answer where measurable.

**Why the cache matters.** With full multi-head attention and a distinct key and value cache for every executed block, the cache occupies $2BTAdb$ bytes for batch $B$, context $T$, width $d$ and $b$ bytes per element. At 1,024 tokens in 16-bit precision, the illustrative D8 needs 20 MiB per sequence and R-LN-100 needs 75.75 MiB. At batch two, weights plus cache would be about 121 MiB versus 153 MiB respectively, before workspace. These are hypothetical exact-cache costs. Any cache sharing or recomputation must be measured for quality, time and memory.

- **Interactive use.** Measure cold load, time to first token, median and tail decode latency and maximum usable context at batch one.
- **Batch science.** Queue independent proof obligations or executable numerical tasks. Compare serial, batched and pipelined scheduling on identical inputs. Measure verified completions per hour, queue delay, energy and failure rate. Overlap independent jobs where possible. The next recurrent pass of one job still depends on its previous pass.

A useful deployment result specifies the device and workload for which a student meets both quality and resource limits. Record a storage-only win if runtime memory or throughput fails.

## Decisions required before any future freeze

Specify dataset and teacher revisions, independent splits, minimum useful effect, non-inferiority margins, compute tolerances, device limits, seeds, replication and stopping rules before inspecting outcomes. Choose the primary contrast and budget per study. Use paired uncertainty intervals over task families and training seeds, account for multiple depth comparisons and confirm selected settings on fresh data. A compression claim requires a smaller artifact and a lower confidence bound for student minus baseline quality above $-\delta$, where $\delta>0$ is the prespecified acceptable loss. Treat underpowered comparisons as inconclusive.

## Related work

- [Hinton, Vinyals and Dean, Distilling the Knowledge in a Neural Network](https://arxiv.org/abs/1503.02531) motivates teacher supervision.
- [Bae et al., Relaxed Recursive Transformers](https://proceedings.iclr.cc/paper_files/paper/2025/hash/54d6a55225cebbdc16fbb0e45c5bdf2b-Abstract-Conference.html) combines weight sharing, loop-specific adapters and distillation. Keep these mechanisms distinguishable.
- [Geiping et al., Scaling up Test-Time Compute with Latent Reasoning](https://arxiv.org/abs/2502.05171) studies recurrent inference and cache tradeoffs. Programme R asks about training at the intended depth under explicit resource constraints.
