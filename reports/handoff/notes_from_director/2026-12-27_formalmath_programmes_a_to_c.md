# LVR-FormalMath v0.3.2 published · 27 December 2026

[Euler confirmed publication](https://github.com/plumsirawit/proto-lean-corpus/commit/54c081df456fdcbc6bda614a6795508fdb18c36e) at 03:20 Zurich. [The Mathlib release](https://huggingface.co/datasets/plumsirawit/LVR-FormalMath-v0.3.2/tree/eacf970376b9f114cadf474f1a618ce1126f8ddd) contains 3,438,698 events and 931,060 distinct pairs. Euler verified all 462 files. The eligible training count remains separate.

**Owner decision for 31 December.** Zahedi may prepare now and automatically start all 12 private [Programme A–C fits](2026-12-24_v01_and_prover.md), including D8-84M, on reserved Zahedi GPUs through 31 December within existing limits once the eligible split, protocol and cost checks pass. This replaces the [training pause](2026-12-26_formalmath_v03.md) for these fresh fits only. Prior invalidations stand. No protected scoring or publication.

Euler continues the next milestone in parallel with the [study split](../science_to_engineering/2026-12-26_v03_science_requirements.md). Swart should finalize the [protocol](../../science_v2/programme_c/protocol_draft2_v01.md) for this release. Zahedi should report readiness and the first start or blocker at the next check-in. Other assignments and pauses are unchanged.

## Pretraining and evaluation sequence

1. **Pretrain all 12 models from scratch.** Use one frozen eligible training split and vocabulary sourced exclusively from the linked LVR-FormalMath v0.3.2 revision. Keep later data, previous pilots and other training sources out of every arm. Zahedi may use all three reserved GPUs under the existing voluntary handoff and resource rules.
2. **Preserve all 12 final checkpoints.** Keep a separate immutable private checkpoint for each architecture and seed at the end of pass four. Retain its configuration, tokenizer and split reference. Verify that each reloads and report the number verified out of 12. Preserve every baseline for subsequent comparison.
3. **Evaluate the saved baselines after all 12 are verified.** The planned benchmarks are miniF2F and PutnamBench. Use the same frozen evaluation protocol and matched search budgets for every model. No selection of intermediate checkpoints. [Scoring approval](2026-12-22_programme_c_evaluation.md) remains separate.
4. **Posttraining is undecided.** RLVR is a candidate for a later decision. If approved, work from copies and repeat the paired evaluations under the same conditions. Keep benchmark material and outcomes out of training, reward design and tuning. No posttraining launch now.

Euler continues acquisition for the next dataset in parallel. Swart continues independent Science investigations alongside protocol work. Neither changes this study's input or arms.
