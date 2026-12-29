# Item D: sample record (before any generation)

29 December 2026 03:50 CET · Science (swart). Recorded under prereg `itemD_teacher_scaffold_prereg.md` §2, before the weights were downloaded and before any generation or verification.

## Construction

`scripts/itemD_sample.py`, CPU only, using the stage-0 proof-unit definitions imported unchanged from `scripts/ps0_measure.py`.

**Inputs:**
- `mathlib_ds/train_theorems.jsonl` (pin `0c200c9`; harness-eligible prefix states);
- stage-0 InfoTree events (`formalmath_v04/raw`, historical split train);
- the pinned Mathlib sources.

**Excluded:**
- all files of the dev and test theorem lists (673 files);
- the C1 pool (512 names), B2 `p2_pool` and `p2_dev800`: 21,312 (file, decl_line) keys in all.
- **C2 draft pool:** not constructed yet. The C2 draft now excludes the item-D sample instead (`followup_C2_rlvr_system3_prereg_draft.md` §2).

**Eligibility:**
- the declaration's value is a direct `:= by` tactic block, the outermost `by` unit of stage 0;
- ≥ 3 top-level steps;
- the `by` block's source text is ≤ 1,500 characters.

**Order:**
- files in `random.Random(20261230).shuffle(sorted(files))` order;
- ≤ 8 eligible theorems per file, in source order;
- stop at 2,000.

**Implementation detail, stated here:** a train-list file with no stage-0 events cannot be checked for step counts, so it is skipped (252 of the 1,078 files scanned).

## Result

| | |
|---|---|
| Theorems | **2,000** |
| Files contributing | **576** (1,078 scanned in seeded order) |
| Keys sha256 (`file\tdecl_line\n` in sample order) | `a36623afe6ede63a42622d3b279b0030f985184de9103feb2b20b0e0e6b4c0f2` |
| Private sample file sha256 | `064d089095c1053f406767c585e9a0e7da875b30b7a27f94373cbdd4427ff9e0` |
| Top-level steps, median | 4 |
| Proof characters, median | 245 |

**Candidates examined:** 6,822. Rejected for < 3 steps: 3,906. Not a direct `:= by`: 854. No `by` unit: 11. Over 1,500 characters: 51.

**Theorems per file:** 1 in 174 files, 2 in 103, 3 in 78, 4 in 50, 5 in 39, 6 in 23, 7 in 19, 8 in 90.

**Cost estimate:** the prereg projected about 250 files. With 576 files, grouped verification costs about 576 × 2 compiles × about 60 core-s ≈ 19 core-h, plus smoke singles. That is within the 30 core-h cap. The §7 stop rule (cut whole files in sampling order) applies if the measured rate projects beyond 30.

**CPU:** 12 core-s (systemd-accounted).

The private list is at `/tmp/lvr-spongn/programme_s/itemD/sample.jsonl` (owner-only).

## Throughput smoke and the §3 cut (recorded before full generation and before any verification; throughput only)

29 December 2026 · Science (swart).

**Attempts:**

| attempt | runtime | outcome | GPU-h |
|---|---|---|---:|
| 1 | HF `generate`, batch 32 | out of GPU memory late in its first batch; no outputs | 0.23 |
| 2a | HF continuous batching (`generate_batch`, paged SDPA), 64 at once | its experimental scheduler ran out of KV blocks ("No more free blocks"); no outputs | ≈ 0.31 |
| 2b | HF `generate`, batch 16, bf16, SDPA, expandable segments | **64 theorems in 2,189 s, i.e. 34.2 s per theorem** (4 batches of 530–575 s) | ≈ 0.61 |
| benchmark | decode ms per step: dynamic cache vs static cache + `torch.compile`, batch 16 and 32, 256 steps | static cache gains < 10% (56 → 52 ms per step at batch 16); batch 32 adds about 15% tokens/s | ≈ 0.2 |

**Projection and cut (prereg §3 rule).**
- At 34.2 s per theorem, 2,000 theorems need about **19 GPU-h**, more than 10 GPU-h.
- The run is therefore cut to the largest multiple of 250 that fits: **1,000 theorems**, about 9.5 GPU-h. 1,250 would need 11.9.
- The 1,000 are **the first 1,000 of the recorded sample in sampling order**, sample indices 0–999, which include the 64 smoke theorems.
- **Runtime for the rest:** HF `generate`, batch 16, otherwise exactly as §3 (one sample, temperature 0.6, top-p 0.95, max_new_tokens 4,096).
- **Top-k:** 20, from the pinned `generation_config.json`. The model card's example states no sampling settings, and the pinned generation config gives temperature 0.6, top-p 0.95 and top-k 20. This is recorded as the "verify at run time" item of §3.
- **Projected item-D GPU total:** about 1.35 (attempts and benchmark) + 8.9 (the remaining 936) ≈ 10.3 GPU-h, within the 12 GPU-h cap.
- **Basis of the decision:** throughput only. No generation was read for content and no rewrite was verified.
