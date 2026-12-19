# Track D · 19 December 2026, 02:55 UTC

D0/D1 active until 22 December 02:44 UTC at latest. [Scope](README.md) · [Roadmap](ROADMAP.md) · [Ledger](ledger.tsv) · [Runbook](../../track_d/README.md)

* [D0 CPU](baselines/kimina.md) complete. Both checkpoints 4/4 on short Valid arithmetic, zero additional solves over either symbolic control. No training reproduction or published benchmark replication.
* D0 mixed Valid @4 queued in tmux server lvr-track-d, session d0-mixed, 0.65 h ceiling under v1. Claude's three legacy PIDs match READY. Live wrapper matches 404562c. All coordination tests passed in the private environment. No Track D GPU use at this snapshot.
* [D1 synthetic](training/graphs.md) complete. The random dense decoder rarely finds even one-step witnesses. Recovery verified bit-for-bit. No evidence to scale.
* [Data](datasets/README.md) screened. D1-E1 CPU paired human imitation running in d1-e1. Long window first. Next check greedy tactics in original Mathlib prefixes. No RL, distillation or expert iteration started.
* No locked splits, reserves, model uploads or main writes. Main reviewed through e09303a. Await science handoff on R-tok. Check shared and local controls before resuming. Interim report due 20 December 02:44 UTC.
