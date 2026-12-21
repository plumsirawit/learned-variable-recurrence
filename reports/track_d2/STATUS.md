# D2 · formal-only mathematical learning · 21 December 2026

**Hypothesis B and F2 are fixed by owner directive.** The goal is an open-weight Lean prover, eventually around 1B parameters, initialized from scratch. Natural-language transfer is untested and out of scope. No experiment on that question is proposed or authorized. D2 owns tokenizer, model, training and evaluation. [Track E](https://github.com/plumsirawit/learned-variable-recurrence/blob/8eb0536fc54a871cfb88c85706e57f306809d48a34e217c87d5e6b7eb69d1e0b/reports/track_e/README.md) is planning only. No E data or workers assumed.

[Current roadmap](ROADMAP.md) · [F2 registry](DATA.md) · [Demonstrator](PROPOSAL.md) · [ledger](ledger.tsv)

## Reset and exposure

At 54ceb99 there was tokenizer exposure to prose but zero paper gradients. Between that report and the amendment, a 46.35M engineering rehearsal **did** process paper and non-Lean tokens. [Receipt](ready/validate.json) shows 3,302,968 paper-stream predictions including separators per trajectory. Two identical data traversals occurred. The three data-comparison arms were packed but never trained. All prior model states, vocabularies, SFT schedules, caches, prompts, stream IDs and cost projections are historical. F2 uses a new private root and explicit input allowlist. Legacy D2 training and packing entrypoints are disabled. Preserve all original artifacts. [Retired evidence](https://github.com/plumsirawit/learned-variable-recurrence/tree/f0d500e/reports/track_d2) remains accessible for audit. Do not use the retired designs.

No protected data reads, new development scores or performance claims. No 126M allocation or training. No C0 changes or work on another branch. D0/D1 remain closed. Reservation and STOP conditions in the roadmap govern D2.

## Measured F2 readiness

* Built a fresh [8,192-ID byte BPE](f2/bpe.json) twice with identical hashes. All eligible fields round-trip. The [formal register](DATA.md) separates 3.16M direct source positions from 38.25M total dense content positions. It covers 48,612 normalized theorem keys and 15,924 locally replayed supervised proof bodies. All 3,090 continuation targets reconstruct their parent. There are 26,985 supervised state/action records. No external teachers or E data.
* [Overlap](f2/overlap.json) is material. 49.12% of dense content participates in recurring 32-token windows in the audit. No supervised statement has multiple retained solutions. The [E handoff](TO_TRACK_E.md) requests additional theorem families, distinct proof strategies and checked transitions, with no fixed billion-token quota.
* [Cold checks](f2/challenge.json) passed 64/64 trusted training proofs in original and fresh-name prefixes. Cheap tactics closed 11/64. No student outcome is implied.
* [Three-GPU smoke](f2/gpu.jsonl) under the continuing ceiling used a 42,152,448-parameter random initialization, seed 20261221. Each trajectory processed 3,932,160 dense predictions and 57,449 supervised labels on 1,119 rows. Two traversals for recovery testing total 7,864,320 dense predictions and 114,898 labels. Both endpoints matched exactly after separate process restarts at dense step 16 and supervised step 6. [Independent CPU check](f2/recover.json) found four finite, lineage-matched images. No checkpoint is a future initializer.
* Timed F2 jobs consumed 3.795 CPU-hours and 147.66 GPU-seconds including the voluntary handoff. The guard journal totals 608.87 GPU-seconds across D2. The [ledger](ledger.tsv) includes failed timed jobs, excludes incidental editing, compilation, diagnostics and unit tests. The GPUs were released.
* The [CPU dry run](f2/plan.json) covers all 873 proposed updates. [Owner decision](PROPOSAL.md) requested for a single 126.64M feasibility run only. Forecast 0.562 aggregate GPU-hours with contingency, cap 2. Frequent clipping in the short smoke and limited independent data are material risks. No evidence of competitive strength. [Reproduction and recovery](../../track_d2/README.md).

On 21 December the upstream check found main af14323, historical engineering f4b94a5 and E 8eb0536. No E activation assumed.
