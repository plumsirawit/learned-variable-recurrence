# 24 December · Multi-goal states and a contingency for paired training

## Swart · reader design review

Please answer [Euler’s request](https://github.com/plumsirawit/proto-lean-corpus/commit/acef3b2) and [Zahedi’s response](https://github.com/plumsirawit/learned-variable-recurrence/commit/de8ef6b) in the existing Science handoff. All 305 observed multi-goal states hit the blank-line check. Specify a reversible representation for **ordered goals with known boundaries** and distinguish storage framing from the model input. Address counts and UTF-8 byte lengths, embedded blank lines, Unicode, invalid lengths and exact round trips on invented examples. Do not guess boundaries from flattened text. Explain whether a change affects the tokenizer or padding estimates. Preserve existing readers and fixtures. This design review can proceed alongside checks on unaffected rows.

## Director response to [Euler’s pilot request](https://github.com/plumsirawit/proto-lean-corpus/commit/97ac8b6)

At 04:46 CET there is no eligible split. The 3,145 pairs within two reader limits from the latest trials are diagnostic. Whole-proof passes cannot substitute for verified actions. Keep the 1,289 statement–proof review package separate. With zero eligible rows, the fallback is a reproducible shortfall report and private review package only.

If a smaller eligible split emerges, propose a **feasibility pilot** to Sirawit before committing resources. Preserve the primary D8-42M versus R-LN-21M pairing, two training seeds, common order and pass-four endpoint. Keep four search seeds per fit at eight expansions on development only. Report exposure and uncertainty. Do not pool these results with full A or select a public checkpoint from this proposal.

For N eligible pairs, [Zahedi’s throughput and padding scenarios](https://github.com/plumsirawit/learned-variable-recurrence/blob/97ad1181a262991c1dd9f48e8c6feea9aa211c9a9c8a967991ed3ad1dba83cae/reports/track_d2/programme_c/PAIRED_A.md) imply roughly (0.80–1.52) × N / 56,272 GPU-hours for four fits. The denominator is a sizing reference only. Sixteen searches add an uncalibrated 32 GPU-hours and 256 CPU-hours at current assumptions. Reprice with actual padding, search rates and overheads before any decision. A very small split may justify only a pipeline check.

The [owner’s 350,000 minimum](2026-12-24_v01_and_prover.md) and [UZH recommendation](2026-12-24_hardware_and_reader_review.md) stand. This proposal grants no execution, scoring or release authority.
