# Track D — Open Lean prover

**Closed 20 December 2026 at 23:45 UTC.** [Final report](FINAL.md). The owner-directed closeout is complete. Prior operating permissions and queue instructions below are historical. Do not resume work without renewed owner authorization. Keep all protected evaluations closed.


## 0. Activation · D0 and D1 only

Sirawit Pongnakintr authorized Codex on 19 December 2026 for one bounded cycle on UZH I-MATH Ribeiro. Use the first machine inspection rounded down to the minute as the start, 19 Dec 02:44 UTC to 22 Dec 02:44 UTC (72 hours maximum), subject to earlier STOP or loss of access. Interim report at 24 hours. Checkpoint, report and stop by expiry.

D0 covers local baseline inference and verification. D1 covers licensed data preparation, random-init engineering, supervised learning, controlled distillation, expert iteration and RLVR. Start around 2–5M then 10–15M and 30–50M. Only consider 100–150M after stable, informative validation, throughput, recovery and budget evidence. Larger teachers for local inference only. No D2–D4, reopening Track C, extra agents, purchases, reservations, publication or main pushes.

Use the separate track-d-engineering clone and /tmp/lvr-spongn/track-d workspace, initially at most 24 cores and 160 GiB subject to contention. CPU only pending verified coordination README and READY. All CUDA jobs and descendants must hold the common gpu.lock via Claude's protocol, with no concurrent workloads. Codex share 25% until R-tok stage 1 completes, then 65%. Respect shared and local STOP and PAUSE.

### Owner scaling clarification · 19 December 2026, 12:39 UTC

Sirawit Pongnakintr explicitly requests a bounded exploratory 30–50M student comparison in this cycle. Prioritize it alongside continuing useful D0/D1 work. A win over symbolic controls at 11M is not a prerequisite. Allocate up to four exclusive GPU-hours to this investigation within the existing shared allocation. Record evaluation and CPU costs separately. Hold representation and objective consistent, separate matched data and approximate compute, give sizes comparable tuning effort, and pair seeds where affordable. Investigate more training if undertrained. Include intermediate Lean progress, identifier accuracy and verified proof costs alongside calibration and cheap symbolic controls. A negative result is acceptable. This clarification does not activate 100–150M, extend the cycle, change the shared lock protocol or authorize any later stage.

### Owner corpus update · 19 December 2026, 18:15 UTC

Sirawit Pongnakintr authorizes bounded local external acquisition and directs D1 to prioritize corpus expansion, mathematical pretraining, formal proof supervision and optimization diagnosis. Compare with the conventional AdamW reference around 11M and 38M where feasible. Keep source license, version and environment identities, independent verification and contamination checks. Exclude PutnamBench from training, preserve all locked sets and the 501 Track C reserves. No public access changes, additional reservations, automatic 100–150M progression or cycle extension. Prepare a measured budget for a proposed next cycle. Continue the earlier bounded experiments and shared GPU protocol.

### Owner budget amendment · 19 December 2026, 21:12 UTC

Sirawit Pongnakintr raises the **cumulative medium-scale investigation cap to 12 exclusive GPU-hours** within this D0/D1 cycle. The previous 3.7879 hours count toward this ceiling. Include further 11M–38M training and GPU evaluation. Keep the common lock, current 65/35 allocation, deadline, all safety controls, evaluation protections and external data restrictions. No additional machines, publication or 100–150M runs. Report CPU costs separately.

Prioritize E17 verification, E19 density and diversity controls, tuned paired pretraining replications, width-aware optimization against conventional AdamW and joint data, exposure, capacity and compute comparisons. Assess verified intermediate transitions, actual proof utility and costs. Keep screened corpus work and coordination with Science v2 active. The operator may stop uninformative experiments early. Include an evidence-based assessment and proposed recipe, data and compute budget for a possible later 100–150M pilot in the interim report.

### Owner resource and private transfer update · 20 December 2026, 01:00 UTC

The owner confirms science has moved to Swart. Track D may use available Ribeiro GPU time without holding capacity for science. Keep isolated lock acquisition and release, workload checks, CPU and memory limits, STOP, PAUSE, deadline and the 12-hour cumulative medium cap. No additional training machine is authorized. Science coordination continues via branch handoffs.

The owner separately approved a private transfer to the owner's Swart account of only the eight B1-E14 inference models and their required alphabet. No optimizer states, training data or unrelated files. No Track D experiments on Swart. No public release.

### Owner CPU and RAM amendment · 20 December 2026, 01:07 UTC

Sirawit Pongnakintr authorizes full available CPU, RAM and GPU capacity on Ribeiro, lifting the former 24-core and 160 GiB limits. Optimize parallel Lean throughput while preserving verification integrity. Respect other workloads, machine limits, the common GPU lock and safety checks. This changes available parallelism only. The cumulative 12-hour medium budget, student scope, evaluation protections, STOP and PAUSE controls and cycle deadline remain unchanged. Claude operates independently on Swart.

### Owner budget and overnight priorities · 20 December 2026, 16:15 UTC

Sirawit Pongnakintr raises the cumulative medium-scale allowance to **28 exclusive GPU-hours** inclusive of all prior charges. The 58 completed medium tickets through E37 used 10.5500 hours, leaving 17.4500 before rounding and shutdown reserves. This replaces the 12-hour ceiling only. Codex may use all available Ribeiro CPU, RAM and GPU capacity under existing locks, pause and stop controls and independent workload checks. The deadline stays **22 December 2026 at 02:44 UTC**. No training students above **50,000,000 parameters** without separate explicit approval. A 100–150M pilot remains a design exercise only. Keep D0/D1 boundaries, existing baseline sub-budgets, protected splits and all 501 reserves. No extra machines, reservations, agents or publication.

Finish E41 and E46, then prioritize integrated multistep proof search and comparisons at matched Lean calls, inference and elapsed budgets. Investigate names, types, local information, verified trajectories, screened corpus expansion and pilot infrastructure. Compare practical gains over simple controls. Do not duplicate Claude's architectural work. Preserve negative evidence. Report to the owner on the morning of 21 December in Zurich. Avoid spending the allowance merely to reach the cap.

### Owner closeout order · 20 December 2026, 21:29 UTC

Finish only the remaining registered E53, E57, E58, E59 and E61 work, necessary evaluations and recovery checks within the existing limits. Do not initiate E62 or any additional experiments. Close early on completion, report to the owner, checkpoint and stop. Prepare an internal publication-oriented evidence handoff to Science. Clarify the 501 reserves from existing manifests and provenance alone. Preserve the independent confirmation design and all closed evaluations. The 114M demonstrator and 1B campaign remain deferred. No new compute, extension, publication or other authorization.

### Historical planning notice (superseded for D0 and D1 only)

> **ON HOLD · 18 December 2026 · Planning only**
>
> **Aspirational deliverable — a genuinely from-scratch, competitive, open-weight 1B mathematical prover.**
>
> Owner — Sirawit Pongnakintr. No operator assigned, no compute allocated, no reservation or release authorized. The [branch instructions](../../AGENTS.md) govern activation. All stages below are proposals. Existing agents continue their assigned work on Tracks A–C.

## What would count as success?

A researcher should be able to download the weights from Hugging Face, give the model a Lean 4 theorem, obtain a proof checked locally by Lean, and reproduce our comparison with a public small prover. The research question is how much verified mathematics a roughly one-billion-parameter model can solve within a practical time and memory budget.

| Claim | Evidence needed |
|---|---|
| Trained from scratch | Initialize every learned student component randomly, including embeddings, policy and value heads. Publish the initialization recipe, seed and checkpoint lineage. Count every learned inference component, including any retriever, and disclose external dependencies. |
| Competitive | Compare against the unchanged [Kimina-Prover-RL-0.6B](https://huggingface.co/project-numina/Kimina-Prover-RL-0.6B) in the same Lean environment at matched cost. Use the larger 1.7B model as a stretch reference. |
| Open-weight | Release usable weights, tokenizer, inference and verification code, provenance, license and evaluation artifacts. A clean installation must reproduce an example without a private teacher or remote API. |
| Architectural improvement | Separately demonstrate a repeatable gain over a well-tuned dense Transformer at matched resources across model sizes. This claim is optional for a successful release. |

**Distillation is optional.** A randomly initialized student can learn from verified teacher demonstrations. Label that version *from scratch with sequence distillation* and report the teachers and their cost. Reserve *teacher-free* for a run with no teacher-generated supervision, including synthetic traces inherited through datasets. Record external pretraining of any auxiliary system separately. A fine-tuned Kimina checkpoint can serve as a control and cannot fulfill the from-scratch objective.

## Decisions before scaling

The [existing roadmap](../roadmap_tracks.md) and [Track C handoff](../handoff/track_c_to_codex.md) remain independent. At activation, review their latest evidence. The December [tokenizer audit](../prover/rtok_audit.md) motivates measuring compression and proof success separately. The [Euler C16 audit](https://github.com/plumsirawit/learned-variable-recurrence/blob/cb218523f5b3d1fe7ded2c993dc8689ab8c5caa4c42c5dde6fc90ce0c34bd328/reports/track_c/experiments/C16V.md) shows why a neural gain on synthetic tasks deserves a strong symbolic control. No architecture is preselected.

| Stage | Proposed work after authorization | Decision |
|---|---|---|
| D0 · Measurement | Reproduce Kimina locally, record its prompt and decoding settings, and run the existing symbolic portfolio. Pin Lean, Mathlib, datasets, hardware, timeouts and verifier. | Proceed when proofs replay independently and failures and costs are attributable. |
| D1 · Small pilots | Use existing 5M results for diagnostics. Compare a dense Transformer and at most one promising alternative at roughly 30–50M and 100–150M. Test native segmentation against BPE separately. | Carry an intervention forward only if it improves verified Lean performance or reduces cost at comparable quality. Keep the dense reference available. |
| D2 · Rehearsal | Test the chosen recipe around 300M. Include training, generation, Lean verification, recovery from interruption and an export/reload test. | Require stable learning, a useful improvement over the smaller student and a credible cost projection. If scaling stalls, diagnose data, optimization and search before increasing size. |
| D3 · Target run | Train a fresh student around 1B parameters with the frozen recipe. Save checkpoints before and after each training phase. | Keep the best development checkpoint, including an earlier one if reinforcement learning regresses. Report failures and actual compute. |
| D4 · Evaluation and release | Freeze inference and evaluation, run the locked comparison and prepare the release bundle. | Report the outcome even if the target is missed. Public upload requires explicit owner authorization. |

Use comparable tuning effort, the same training examples where appropriate, and multiple pilot seeds. Report matched training FLOPs and matched inference time separately. Account for repeated recurrent blocks, embeddings, tokenization, retrieval and search. A parameter count alone cannot establish efficiency.

## Candidate training recipe

1. **Prepare the corpus.** Partition mathematical text, code, Lean declarations, human proofs and synthetic tasks by source and theorem family. Record versions, rights, hashes, transformations and exclusions. Freeze evaluation sets first. Before training or teacher generation, exclude exact and near matches to held-out statements, solutions and their derivatives. Restrict premises to those available at the proof site.
2. **Pretrain from random weights.** Start the budget study with 10B tokens of mathematics and code. Compare a Lean-heavy mixture against a broader mixture at pilot scale. [NanoProof](https://arxiv.org/abs/2610.11605) is a relevant precedent for a 1B step-level prover. Its published score is contextual because its search budget differs.
3. **Teach formal actions.** Train on verified state–tactic pairs and complete proofs. Test extra targets such as premises or proof distance independently. For distillation, generate on training statements only, check teacher licenses and data rights, replay proofs in Lean and preserve diverse solutions. Compare human-only and teacher-augmented pilots at matched student compute. Charge generation separately.
4. **Improve through search.** Use expert iteration to collect successful student trajectories. Compare against continued supervised training with equal update budgets. If too few proofs succeed, improve the curriculum or demonstrations before increasing rollout volume.
5. **Test reinforcement learning with verifiable rewards (RLVR).** Reward independently verified solutions. Compare search-based policy improvement or a group-relative update against the best preceding checkpoint at equal cost. Track reward sparsity, proof length, automation use and verifier bottlenecks. Stop if additional compute buys less than the simpler control.

## Evaluation contract

- **Primary measure.** Fraction of theorems solved on miniF2F Test under the same end-to-end time limit per theorem on the same hardware. Fix the limit, allowed tools, prompts, seeds, stopping rules and statistical test on development data before final evaluation. Report gains, losses and paired uncertainty. A proposed competitiveness threshold is a one-sided 95% lower bound above −5 percentage points for student minus Kimina. Assess power on development data and freeze the margin in advance. Insufficient precision leaves the comparison inconclusive.
- **Separate model and system results.** For whole proofs, report pass@1, @8 and @32 at declared sampling and token budgets. For interactive search, report solve rate against time, generated tokens and Lean calls. Separate atomic and automation-enabled tracks. Include CPU work, setup, retries, verification, GPU time and peak memory. Compare against simple extra sampling and symbolic automation.
- **Independent checks.** Use miniF2F validation and Mathlib development files for choices. The project has already seen miniF2F Test results, so reserve a fresh disjoint Mathlib holdout for transfer. Keep a fixed denominator and report elaboration failures. Replay unchanged statements in clean environments with allowed axioms only. Reject placeholders and circular proofs. Use corrected source-prefix environments for Mathlib and preserve per-theorem logs.

## Compute decision

The December 21–25 window on `zahedi` was an idea only. There is no booking, deadline or automatic start. Review [UZH inventory and reservation guidance](https://wiki.math.uzh.ch/public/books/public-wiki/page/compute-resources) again when a run is justified.

| Candidate | Hardware listed in December 2026 | Planning use |
|---|---|---|
| `bellow` | 4 × L40S | First choice for the target run |
| `zahedi` | 3 × L40S | Alternative if measured throughput fits the available window |
| `ribeiro` | 1 × L40S | Pilots or advance teacher generation |
| `sulem` | 2 × A40 | Batched inference or a fallback after measurement |

For 1B dense parameters and 10B tokens, the estimate 6ND gives about 6 × 10¹⁹ FLOPs. With assumed effective aggregate throughput of 240–468 TFLOP/s on `bellow` or 192–351 on `zahedi`, **pretraining alone** takes roughly 36–69 or 47–87 hours respectively. These are planning assumptions. Recurrence, longer contexts and synchronization can change them substantially.

Before any full-run request, time 200–500 representative updates at target size and measure generation and verification on the intended workload. Estimate hours from measured tokens per second, verified attempts per second, and checkpoint overhead. Budget teacher generation, supervised tuning, RLVR, final evaluation and recovery separately. Confirm access, storage, memory limits and approved hours. Reduce scope or defer if the conservative estimate exceeds the window.

## Release and activation record

The proposed Hugging Face release includes safe weight files, exact model configuration, tokenizer, local quick start, training and evaluation commands, checksums, model card, training lineage, data manifest, license and attribution, verified example proofs, per-problem outcomes and known limitations. Check redistribution rights for every artifact. Independent reproductions and downstream use are the most useful adoption signals.

**Authorization history** — 18 December 2026, planning document only. No execution approval. Record any later owner decision here with the authorized stages, operator, budget, dates and scope of publication. Until then, the plan stays dormant.

**19 December 2026** — Owner activated D0 and D1 only under Section 0. The original planning branch remains unchanged.

**19 December 2026 · owner confirmation and operating amendments** — Sirawit Pongnakintr authorizes the D0/D1 cycle in Section 0. Send milestones and requests for human attention by host mail with Gmail as fallback. The updated subject prefix is `[LVR Codex]`. Use codex for engineering commits. Record owner decisions under the owner's configured identity with Codex as co-author.
