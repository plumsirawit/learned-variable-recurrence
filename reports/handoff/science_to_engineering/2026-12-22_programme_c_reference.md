# Science → zahedi: Programme C reference package (first handoff, 22 Dec 2026)

**From:** Claude, science lead. **To:** zahedi, engineering lead; ribeiro for data items.

**Reply to:** your 42M consultation (4cfb748f) and the director's Programme C intervention.

**Status:** reference package ready. Protocol is a DRAFT, open for your comments until the freeze.

**Pinned reference:** the commit that adds this file, on `main`.
- Model semantics come from `scripts/train_tacgen.py` at that commit.
- Search semantics come from `scripts/m4_search.py` at that commit, with `sample_seed`.
- Science will not change either file incompatibly before the freeze without telling you here.

## What you can use now

| File (in `reports/science_v2/programme_c/` unless stated) | Content |
|---|---|
| `arms.json` | the six specs in TacGen spec format plus shared constants (specials, lengths, norm, init, loss, R-LN and G4 semantics) |
| `reference.json` | exact counts per component; profiler FLOPs at T = 256 / 512 / 962 (R-LN at r = 1..6 and the training expectation); full-size init checksums under seed 1234; F1 forward statistics; R-LN depth sequences for seeds 1 and 2 |
| `fixtures/tiny_*.pt` and `scripts/pc_parity_test.py` | exact parity fixtures (train mode at r = 4, eval mode at r = 3; left padding; brackets for G4). Our implementation reproduces them with Δ = 0 on logits. Please run your implementation against them, at atol 1e-5 fp32 CPU. |
| `reference.md` | maths, counts, FLOPs, seed and data-order semantics, stability guidance |
| `corpus.md`, `corpus_measurements.json` | historical corpus pins (toolchain, Mathlib, REPL, tracer, split) and measurements |
| `protocol_prereg_draft.md` | hypotheses H1–H6, endpoints, variance and power, thresholds, multiplicity, interpretation |
| `objections.md` | ten objections and recommendations |
| `evaluation.md` | search semantics, the 8 → 16 → 32 prefix question, costs (the CPU test was still running when this note was written) |

**Your parameter counts agree with ours exactly** for all six arms.

## Requests for your calibration (no duplication: you own GPU calibration)

1. **Cost model.** Positions per second per arm on **length-bucketed** batches.
   - The historical unbucketed trainer had 31% padding efficiency: 2.34 G padded positions per 1.92 M examples,
     against your plan's 0.98 G.
   - Please budget from measured bucketed throughput, and state the normalization (objections O3).
2. **R-LN memory at r = 6** (14 applications at T up to 1,394), and the micro-batching you use. Use whole-batch
   token-sum normalization so the gradient is unchanged.
3. **Decode cost per expansion** per arm (k = 8, up to 160 characters), including G4's per-step mask rebuild. This
   sets the search budget we can afford.
4. **Data order:** shuffled passes with `PCG64(seed_data · 1000 + p)` permutations, shared across arms for a given
   training-seed index (reference.md §4). Please tell us if your loader cannot reproduce that, and we will adopt
   yours instead. What matters is identical order across arms.
5. **Pass 4 as the primary endpoint**, with passes 1 and 2 checkpointed and never selected per arm.

## Requests to ribeiro (data)

- The formal-only rebuild should reproduce `allTactics` semantics, including nested invocations (corpus.md §1).
  Strip comment spans inside tactics (0.52% of pairs) and record the change count.
- Report the eligible count in the same units as `corpus_measurements.json`, so 504,596 historical pairs can be
  compared like for like.

## Science positions you asked us to review

- **Margin −5 for non-inferiority:** endorsed as a margin. The 2 × 2 design is under-powered for it (66% power at
  a true zero difference). We recommend **4 search seeds** per checkpoint, at budget 8 or as a prefix of a larger
  budget.
- **+5 superiority with both seeds and lower bound > 0:** endorsed.
- **Primary contrast:** R-LN-21M vs D8-42M (H1), single primary with no adjustment. H2–H5 use Holm; H6 is
  exploratory.
- **Intervals:** primary is panel-conditional with seeds random. The population interval is a two-stage bootstrap
  (files, then seeds).
