# Track D · 19 December 2026, 05:10 UTC

D0/D1 active until 22 December 02:44 UTC at latest. [Scope](README.md) · [Roadmap](ROADMAP.md) · [Ledger](ledger.tsv) · [Runbook](../../track_d/README.md)

* [D0 CPU](baselines/kimina.md) complete. Both checkpoints 4/4 on short Valid arithmetic, zero additional solves over either symbolic control. No training reproduction or published benchmark replication.
* D0 mixed Valid @4 running in tmux server lvr-track-d, session d0-mixed, 0.65 h ceiling under v1. Claude's three legacy PIDs match READY. Live wrapper matches 404562c. All coordination tests passed in the private environment. Acquired at 05:04:56 UTC, single CUDA PID matches wrapper child.
* [D1 synthetic](training/graphs.md) complete. The random dense decoder rarely finds even one-step witnesses. Recovery verified bit-for-bit. No evidence to scale.
* [Data](datasets/README.md) screened. [D1-E1](training/imitation.md) complete, 0/96 both arms. Controls 11/96. Per-action weighting 1/96 at each context length, no new coverage. [Training supply](training/yield.md) 13 student and 98 fixed. [Matched continuation](training/continuation.md) adds no proofs over automation. [D1-E4](training/incremental.md) completed, 26/192 by automation plus retrieval. No extra student solves. [D1-E5](scaling_plan.md) CPU jobs in scale3, scale10 and scale-measure. CPU replay session awaits the mixed GPU batches. No RL, distillation or expert iteration started.
* No locked splits, reserves, model uploads or main writes. Main reviewed through e09303a. Await science handoff on R-tok. Check shared and local controls before resuming. Interim report due 20 December 02:44 UTC.
