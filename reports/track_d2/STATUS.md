# D2 · formal-only mathematical learning · 21 December 2026

**Hypothesis B and F2 are fixed by owner directive.** The goal is an open-weight Lean prover, eventually around 1B parameters, initialized from scratch. Natural-language transfer is untested and out of scope. No experiment on that question is proposed or authorized. D2 owns tokenizer, model, training and evaluation. [Track E](https://github.com/plumsirawit/learned-variable-recurrence/blob/8eb0536fc54a871cfb88c85706e57f306809d48a34e217c87d5e6b7eb69d1e0b/reports/track_e/README.md) is planning only. No E data or workers assumed.

[Current roadmap](ROADMAP.md) · [F2 registry](DATA.md) · [Demonstrator](PROPOSAL.md) · [ledger](ledger.tsv)

## Reset and exposure

At 54ceb99 there was tokenizer exposure to prose but zero paper gradients. Between that report and the amendment, a 46.35M engineering rehearsal **did** process paper and non-Lean tokens. [Receipt](ready/validate.json) shows 3,302,968 paper-stream predictions including separators per trajectory. Two identical data traversals occurred. The three data-comparison arms were packed but never trained. All prior model states, vocabularies, SFT schedules, caches, prompts, stream IDs and cost projections are historical. F2 uses a new private root and explicit input allowlist. Legacy D2 training and packing entrypoints are disabled. Preserve all original artifacts. [Retired evidence](https://github.com/plumsirawit/learned-variable-recurrence/tree/f0d500e/reports/track_d2) remains accessible for audit. Do not use the retired designs.

No protected data reads, new development scores or performance claims. No 126M allocation or training. No C0 changes or work on another branch. D0/D1 remain closed. Reservation and STOP conditions in the roadmap govern D2.
