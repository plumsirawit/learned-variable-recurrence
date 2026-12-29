# Fixed-dose expert iteration · frozen protocol

30 December 2026 CET · [Owner decision](https://github.com/plumsirawit/learned-variable-recurrence/blob/eff80233/reports/handoff/notes_from_director/2026-12-30_ribeiro_fixed_dose_and_autonomous_ei.md).
Plum resolved the [file exclusion question](STATUS.md) on 30 December
before any fit. Exclude all files sampled for replay across all fits and
all C1b target files. The registered C1b verdict remains unchanged. This is a separate exploratory measurement.

## What the comparison can show

Estimate the effect of substituting C1b union pairs for half a replay
batch under a fixed update schedule. A win against replay paired with
a loss against the original parent would still be a deployment loss.
All four datasets fall short of the 512-pair breadth threshold proposed
for a future teacher comparison. Even a precise null here would leave
the value of updating a teacher on a broader pool unresolved.

## Data and separation

Require the pinned v0.3.2 release at `eacf9703`, the four pass-four
Programme C checkpoints and the authenticated Prover-Euler union
package. Check release digests, package contents, union identities,
round-1 inclusion, checkpoint hashes and every selected replay and NLL
row against the package index. Use the original checkpoint vocabulary.
Only the approved union pairs and historical train replay rows enter
the optimizer. Evaluation statements and NLL references remain separate.

Select one candidate per file from the train-split statement index
at the exact Mathlib pin. Exclude 2,328 replay files and 462 C1b
files, 2,570 in union. Order by SHA-256 over UTF-8
`Ribeiro-fixed-v1`, NUL, file path. Within each file choose the
lowest digest with NUL, decimal declaration line, NUL and name
appended. Select the first 512 exact initial-goal matches.
Serialize compact JSON triples of file, line and name as UTF-8
lines without ASCII escaping, each ending with LF.

Reject missing, extra or duplicate results and unexpected startup failures.
Do not replace a statement after the freeze. The parents saw the released
pairs during pretraining. **This measures generalization beyond the
update files only. It cannot establish transfer to unseen mathematics.**

## Pre-fit commitments

Before selecting statements, the two longest deterministic control
streams covered every replay draw in the eight fits. Independent
regeneration with the original sampler confirmed 12,096 actual draws
and 4,604 unique release indices across the eight streams. Exclude all
512 original C1b ranks including reserves, regardless of success or pair
retention. Euler's full pool list matched. All 512 evaluation files are
in the released training split, with zero overlap against either exclusion.

File-set digests use unique repository-relative UTF-8 paths sorted by
bytes, each followed by LF. The first commitment uses the ordered JSON
triples defined above. All digests are SHA-256.

| Commitment | Count | SHA-256 |
| --- | ---: | --- |
| Evaluation statements | 512 | `32ddd1d91ba81d17a35469fe3c4f12189b0a8ad52ad99e2f6a218a49061192d9` |
| Files used by replay | 2,328 | `c3e2e2274f2beb4af3c699f09ba22dcf56e3eee0d322b67f6b598f819df15162` |
| All C1b target files | 462 | `375136cdedfa4abd1d66860327f4af31c90b0cf703137d5baa083066681b63bf` |
| Exclusion union | 2,570 | `f1d6c6a49ebfd14d90d5accf3ca811c01b9cb329d4052a5c17e65e9484b62fff` |

## Training

| Parent | Union pairs | Updates per arm | Warmup | Student self draws | Replay-only draws |
| --- | ---: | ---: | ---: | ---: | ---: |
| D8 s1 | 202 | 25 | 3 | 800 | 1,600 |
| D8 s2 | 236 | 29 | 3 | 928 | 1,856 |
| R-LN s1 | 275 | 34 | 4 | 1,088 | 2,176 |
| R-LN s2 | 307 | 38 | 4 | 1,216 | 2,432 |

Restart each arm from its own original pass-four model and AdamW state.
Use the [C1b training primitives](https://github.com/plumsirawit/learned-variable-recurrence/blob/9fec663d/prover_euler/pe_c1b_finetune.py)
for windows, label normalization, length sorting, microbatches of eight,
bf16 forward, gradient clipping at one, optimizer, NLL and saving.
Reload optimizer tensors from disk independently in each arm.
With N union pairs train for min(256, floor(4N/32)) updates. Peak LR
is 1e-5, with linear warmup over ceil(0.1 × updates) and cosine decay
to zero on the last step. Save only the final checkpoint. Never select
on NLL, training loss or proof success.

For parent seed s, use the original [C1 replay permutation](https://github.com/plumsirawit/learned-variable-recurrence/blob/9fec663d/prover_euler/pe_c1_finetune.py)
with round 2, seeded by 9000 + 10s + 2. Filter to train occurrences
before taking the required batches. Control uses each contiguous batch
of 64, student uses its first 32 plus 32 self rows. Shuffle each self
pass with Python Random(7919 × (10s + 2) + zero-based pass). Retain
the C1b round-2 depth stream with seed s + 1,200 in both arms. Report
actual supervised positions. Equal row and step counts need not match
token counts.

## Evaluation and accounting

Use the [baseline driver](https://github.com/plumsirawit/learned-variable-recurrence/blob/9c298ac9/ribeiro_pilots/rp_search.py)
with the cached decoder, fixed fresh search seed **7331**, eight
expansions, eight proposals, temperature one, 10 seconds per tactic and
1,800 seconds per statement. Score all 12 cells on the same L40S. Count
only independent cold verifications. Report gains, losses, net count and
percentage-point difference per parent against both replay and no update.
Separate search closes from verified solves. Include timeouts and faults.

For a harm check, compare fp32 pooled human-tactic NLL to the original
parent on the same 2,048 held-out train occurrences. Select four per
file by increasing SHA-256 of UTF-8 `Ribeiro-fixed-v1`, NUL, `nll`,
NUL, decimal zero-based global release index. Include final EOS.
Positive NLL change indicates deterioration on human-reference prediction.
It is a diagnostic, with no model selection or early stopping.

The 6,144 searches and eight fits share **8 GPU-hours and 30 core-hours**
including preflight and failures. Count lock duration and all CPU children.
Check throughput after the initial 100 searches. Stop on a budget,
isolation, input, alignment or verifier infrastructure failure. Count
rejected proofs as unsolved. Preserve incomplete
outputs privately and withhold incomplete comparisons. Keep autonomous
EI separate.
