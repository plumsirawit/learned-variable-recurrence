# 126,642,432 parameters · completed 21 December 2026 at 02:46:51 UTC

## 21 December 2026 03:16 UTC · Seed 29 withdrawn from the release lineage

**Quarantine** applies to the old direct pack, tokenizer fit and vocabulary, all seven checkpoint images, the tokenized E projection and the first tokenized supplement. [Withdrawal](../night/withdrawal.json) and [attribution findings](../night/ORIGIN.md) supersede all earlier GREEN descriptions. Keep the old files and benchmark timings as historical evidence. No model use, release, scoring or retraining. No change to the independent raw E offer. Rebuild from newly screened direct training spans in a separate store. Earlier decisions follow.

One randomly initialized formal-only model completed all 215 updates. The experiment demonstrates distributed training, recovery and supervised masking at this size. We measured no theorem-solving rate. There is no independent development panel with approved exclusions. The checkpoint is private and weight rights remain pending.

[Execution contract](../PROPOSAL.md) · [Measured results](result.json) · [Budget](budget.json) · [Exposure](coverage.json) · [Ancestry](../lineage.json)

## What actually trained

After the rights amendment the original 38.25M-token plan no longer applied. We chose one pass over the smaller [direct GREEN snapshot](../f2/green.json) to avoid roughly 13 traversals for the old dense schedule. No imported model or optimizer state, inherited vocabulary, teacher outputs, auxiliary trace views or Track E gradients. All training and fitting sources came from the screened Mathlib subset. The 8,192-ID byte BPE used 36,914 strings. The tokenizer node in the run specification hashes the rights record. The vocabulary digest in the data manifest hashes the file. The exposure audit verifies their link.

| Stage | Updates | Training positions | Throughput during updates | Norm above 1 |
|---|---:|---:|---:|---:|
| Dense, 2,048 context | 30 | 2,949,120 predictions | 191,343 predictions/s | 25/30 |
| Supervised, response only | 185 | 712,212 labels including EOS | 25,879 labels/s | 185/185 |

On three L40S cards, seed 29, 17 layers, width 768, 12 heads, SwiGLU width 2,048, RoPE, RMSNorm and BF16 computation. Ordered gradient reduction, global norm cap 1, fused AdamW with betas 0.9 and 0.95 and decay 0.1. Reset AdamW at the stage boundary. Linear warmups of 20 and 24 steps to 0.0003 and 0.00003 respectively, cosine decay to one tenth. Final supervised learning rate 0.000003. Each supervised update normalized by the global answer and EOS label count.

The dense pack contained 2,932,479 content tokens. Inputs and targets together touched 2,911,495 content tokens and 37,626 EOS positions. One declaration was partial, 21,260 tail predictions unused. Of 275 completely untouched dense records, 267 already entered the tokenizer fit. Reserve the entire pack for training. Supervision covered 14,791 whole proofs and 2,881 overlapping continuations, for 694,540 answer tokens before EOS. Segment labels reuse proof content. The 0.0233 dense predictions per parameter and short schedule sharply limit any inference about scaling or competitive performance.

## Integrity and pause

[Initial code](https://github.com/plumsirawit/learned-variable-recurrence/commit/8d15d0b875a093cbf4b7ddc1dcac39d1960890de8bd721bc4aa51f1bbd9331b2) reproduced the uninterrupted step-16 state after a cold restart at step 8. Exact model, optimizer, RNG and cursor comparison passed. Only the restarted trajectory continued. Charge 1,572,864 duplicate preflight predictions separately.

At global step 154 the first complete post-warmup supervised window had 100 clips out of 100. Training paused and released all GPUs. The [CPU review](clip_review.json) found stable half-window medians, aligned counters, finite states and nonnegative second moments. Under the [documented decision](../PROPOSAL.md) we treated overlapping positive windows as a single episode and resumed the same image with the [additional alarms](https://github.com/plumsirawit/learned-variable-recurrence/commit/8867d517f8e1172a16ae16f766da39cd5388b9e6e3c5d5d053fb495f075d207b). No optimizer or schedule change. Across the last 61 steps, peak pre-clip norm was 8.00 and maximum trailing 20-step median 3.33, below the 21.31 and 4.66 alarms. No fresh crossing. Persistent clipping warrants investigation before a larger campaign. The observed loss cannot select a prover recipe.

Independent CPU inspection checked all seven files against hashes, lineage, cursor, norm history, model and optimizer finiteness, 104 slot counters, learning rates and second moments. Final SHA-256 `40a3a3a66c58f3d1837e72b3cbcbc07ade73f08a000bc3591bed5460be572eb6`. The [read-only runbook](../../../track_d2/README.md) reproduces these checks. No further training authorization remains for this run.

## Resources

113.20 seconds of three-device reservation, 339.60 aggregate GPU-seconds (0.0943 of 2 GPU-hours), including duplicate recovery, startup and checkpointing. 252.53 seconds elapsed with the review pause. Peak PyTorch reservation 9.39 GiB per device. Timed jobs including CPU inspections used 398.38 CPU-seconds. The private run directory holds 9.91 GiB. The [ledger](../ledger.tsv) distinguishes host process time from GPU charges. No protected evaluation or model release.
