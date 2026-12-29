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
