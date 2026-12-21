> **RETIRED · PRE-F2 EVIDENCE ONLY.** Superseded by the 21 December owner directive. No proposal, recipe, experiment, transfer, training or evaluation in this archive is active. Preserve for audit only.

# D2 decision record · 21 December 2026

**Recommend a matched 46.35M mixture comparison before committing to the demonstrator.** Neither experiment has started. The [three-way design](MIXTURE.md) and this single-seed recipe are separate decisions. No scores on locked or fresh panels informed these choices.

## Executable inputs

The original [conditional estimate](PROPOSAL.md) used 97% papers because that source was available. There was no Lean performance evidence for that ratio. The measured fallback below prioritizes formal mathematics and mathematical programming. It can be built from the [private source registry](REGISTRY.md) using the [runbook](../../track_d2/READINESS.md). All smoke weights are disposable research artifacts, excluded from initialization.

| Stream | Screened content positions | Dense predictions | Share | Passes |
|---|---:|---:|---:|---:|
| Proof-cued arXiv text | 2,047,644,931 | 1,371,557,550 | 68.13% | partial |
| Lean declarations, states and Lean library | 21,578,798 | 86,315,192 | 4.29% | 4 |
| Lean kernel terms and subgoal renderings | 36,972,380 | 110,917,140 | 5.51% | 3 |
| Isabelle, AFP, HOL Light | 101,860,067 | 305,580,201 | 15.18% | 3 |
| Mathematical code | 34,395,256 | 137,581,023 | 6.83% | 4 |
| EOS | — | 1,314,814 | 0.07% | — |
| **Total** | **2,242,451,432** | **2,013,265,920** | **100%** | |

[Packed receipt](ready/mix.json) and [independent source audit](ready/validate.json). Formal plus mathematical code is **31.81%**, with only **9.80% Lean-related**. Direct Mathlib declaration text contributes just 14.25M predictions. A rendered subterm, an action and its source can describe one fact. The pool meets the 2B lower supply target by screened positions. The run consumes **1,566,364,051** first-use content positions and **445,587,056** repeated positions, plus EOS, less one initial context token. It reaches 47,034 papers including one partial. One-pass diversity at scale is a real tradeoff. A requirement to consume 2B distinct positions in the fit would need more compute or fewer repeated formal views.

Within each 5,120-update quarter, shuffle whole documents with the frozen hash order. One pass of code, direct Lean and library per quarter. Introduce one pass of renderer views and other formal languages in each quarter after the first. Allocate remaining positions to a continuous unrepeated paper stream. This puts about 11% nonpaper content in quarter one and 39% later. Preserve within-split attention across EOS. Exclude SFT labels, the holdout, external competition data and all new G candidates from this fallback. Exposure to more Lean-like names and proofs can improve syntax, while other languages and printer output may compete with useful expression modelling.

## Student and schedule

* New seed 29, random initialization, 125,854,464 tied weights. Dense decoder, 16 pre-RMSNorm blocks, width 768, 12 heads of dimension 64, RoPE, SwiGLU width 2,048, causal SDPA, BF16 forward and FP32 parameters and moments. Byte BPE 16,384 including four controls. Use context 2,048 for dense training. Only one SFT row needs more. Use a 4,096 position buffer and right padding by length for supervision, maximum actual bucket 2,624.
* One trajectory, three ordered ranks. Global batch 98,304 predictions = 3 × 4 × 2,048 × 4 accumulated microsteps. No dropout. AdamW fused, betas .9/.95, decay .1, global norm clip 1. Linear warmup 1,024 steps to 3e-4, cosine to 3e-5 at update 20,480. Use [rate and gradient convention](../../track_d2/rehearse.py). Avoid ordinary DDP because its historical fresh restart drifted.
* Reset AdamW on the sole dense endpoint. Warm up 41 updates to 3e-5 and decay to 3e-6 by SFT update 814. Use the [frozen two-sweep schedule](ready/supervised.json). One whole proof per sweep, each other label once across the two sweeps. One row per prompt with causal masking. Sum cross entropy only over response and EOS. Divide by the global label count across ranks and all microsteps. No per-rank mean of unequal target lengths. No teacher, distillation, EI, RLVR, student selection or second seed in this fit.
* 18,123 human whole proofs, 3,901 explicit continuations and 37,985 associated tactics. **60,009 rows**, 1,749,878 distinct-row answer positions before EOS. With repetition, 78,132 rows, 2,567,510 loss positions including EOS and 11,560,576 padded positions. Segments duplicate some whole-proof content. No partial target truncation. Tactics are traced actions attached to successful declarations, without separate terminal proof credit.

## What the rehearsal establishes

[Three-rank log](ready/restart.jsonl) and [CPU reinspection](ready/checkpoint.json). Each trajectory used 32 × 98,304 predictions from the start and eight from the end at double context, followed by eleven scheduled batches and the longest, 1,147 rows and 78,804 response positions. Two traversals, same seed and no reuse of weights across paths. Total optimizer exposure was 7,864,320 dense and 157,608 supervised loss positions. No capability readout. Peak reserved 5,001,707,520 bytes per device at the small shape.

The control measured 414,192 and 358,111 aggregate predictions/s at 2,048 and 4,096, then 63,588 supervised loss positions/s. GPU guard charged 193.76 GPU seconds including startup, voluntary handoff, all checkpoints and restarts. Dense step 16 and supervised step 6 were real process boundaries. Full final state matched across paths, including model, Adam moments, cursor, specification and RNG. Parent hashes differ by design. Every image reloaded on CPU and every model and optimizer tensor was finite. Unit tests interrupt publication and reject corrupt or missing receipts. This does not simulate node loss. Host-local temporary storage can disappear.

## Authorization envelope for a subsequent owner decision

The [cost model](ready/cost.json) scales the slowest measured 2,048 segment inversely by parameter count, and takes the slower of label and update projections for SFT. It includes 88 publication allowances and 30% headroom. A larger collective or a different kernel choice may make even the second case optimistic.

| Scenario | Projected dense positions/s | Three-GPU wall h | GPU h |
|---|---:|---:|---:|
| Parameter scaling | 145,909 | 5.21 | 15.63 |
| Half throughput | 72,954 | 10.42 | 31.26 |

**Proposed limit is 36 GPU h, 12 wall h, 120 CPU h and 180 GiB incremental local storage** for one fit including startup, recovery checks, pauses and diagnostics. No generation or scoring charged to this request. The approximately 1.41 GiB resume images need about 124 GiB for 88 immutable generations. Keep CPU use within budget by limiting threads. Require 15 hours of remaining reservation at launch, the voluntary release guard, a separately verified private backup path and an intact ledger. No copies sent off-host in this work. The 50M constructor and rehearsal guard stay in place. After explicit approval, add a separate exact-count campaign entrypoint and ledger, leaving historical guards unchanged. Pin the implementation, data and environment before step one. Never resume a 46M image as the student.

1. Recompute the hashes before launch. At 126M, duplicate the first 16 updates with a fresh step-eight restore and require exact state. Keep a single lineage. Publish immutable recovery points every 250 updates, at each phase end and before a planned pause. Retain last known-good parent and receipts. Stop for a mismatched state, missing cursor, corrupt stream, device contention, STOP, reservation limit, nonfinite model, moment, loss or gradients, or any verified data leak.
2. Check peak reserved memory under 85% of each device. Reprice using the first 200 updates and every subsequent 250, including remaining saves and SFT. Stop if forecast exceeds any limit. Never schedule past the earlier reservation or guard cutoff.
3. Clip counts were 30/32 and 7/8 dense and 12/12 SFT in the small control. Inspect norms from the start. Stop if more than 95 of 100 consecutive updates clip after the respective warmup. Record per-phase distributions and finite checks. No silent rate changes, retries or extra training. Treat a stop as a failed pilot requiring review.
4. Freeze the endpoint before any exploratory evaluation. Report Lean closures, displaced symbolic wins and timeouts at equal budget. No NLL-only promotion. Keep all existing protected tests sealed. A new independent post-cutoff family set and contamination review are prerequisites for independent confirmation and release claims.

This envelope supersedes the initial 60 GPU h planning bound. A change of stream, scaling of a winning small-model mixture or a decision to add historical demonstrations requires a new measured manifest and updated forecast before authorization. No approval is inferred from approval of a smaller comparison.
