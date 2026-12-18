# Track C · Euler · 18 December 2026

- Branch track-c-euler from 8053b2c. Upstream reviewed through f63ae30. No shared files edited.
- [Assessment](assessment.md) · [literature audit](literature/audit.md) · [ranked roadmap](ROADMAP.md) · [ledger](ledger.tsv) · [run instructions](../../track_c/README.md)
- [C00](experiments/C00.md) reproduced omitted actions and a process restart hazard in a controlled simulation. Ribeiro should audit failure logs before training or timing feedback policies.
- [C01](hypotheses/C01.md) running on one CPU. Analysis 25306155 and [C02](hypotheses/C02.md) 25306521 depend on collection 25306025. No metrics inspected. [C03](hypotheses/C03.md) smoke complete, full job 25306853 submitted. No prior locked suite used. No GPU proposal warranted yet.
- Next read aggregate files only, preserve all outcomes, send milestone email. Use ledger IDs for sacct. If the collector cannot finish, retain partial logs, document the fault and split the identical manifest across deterministic shards. No weights or private data in Git.
- [C04](hypotheses/C04.md) 25306974 waits on the same root outcomes for calibrated routing. C03 seed evaluation hashes match. [Request to Ribeiro](../handoff/proposals/2026-12-18_c00_repl.md) requires no GPU.
