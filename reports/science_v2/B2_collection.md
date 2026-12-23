# B2 main collection: result and extracted Phase I data (2026-12-23 01:27)

**Collection runs:**
- main: D4 seed 1, sample seed 31, 16 expansions, 3 chunks × 32 shards;
- re-run of 34 shards lost to start-up OOM, with identical arguments;
- plus the 2 G0 pilot runs (sample seeds 21 and 22), as G0 specified.
- **GPU: 4.45 GPU-h** for the main collection, against a cap of 10. B2 cumulative: **8.35 of 120 GPU-h**.

| quantity | main pool | + pilots (Phase I data) |
|---|---:|---:|
| train theorems searched | 10,631 | 11,087 |
| theorems with a full-file-verified proof | 1,996 (18.8%) | 2,100 |
| solved by the symbolic control (portfolio + grind, CPU) | 1,178 | 1,236 |
| union, model ∪ symbolic | 2,161 | — |
| **verified proofs beyond symbolic** | **983** | **1,039** |
| states with ≥ 2 distinct verified positives | — | **1,875** |

**G0 projection check:** both thresholds are met, so all arms stay.
- ≥ 1,000 non-trivial verified proofs: 1,039.
- ≥ 500 multi-positive states: 1,875.

**Extracted data** (`scripts/b2_extract.py`; private files in swart scratch):

| file | content | count |
|---|---|---:|
| ei | (goal, tactic) steps of the shortest verified proof per theorem | 3,297 (1,738 not symbolic) |
| pos | states on verified proofs, with their positive sets (found ∪ human at the same exact state) | 3,329; mean 1.66 positives; 2,353 also have a human tactic; 2,694 contain a found tactic not in the human set |
| app | Lean-labelled applicability rows | 450,256 (33.7% positive) |
| val | distance labels (d_traj, d_min) | 29,832 |

- **Goal serialization:** the extractor converts search goals from the blank-line join to the single-newline join
  used by training and the human corpus. This is exact, because no goal contains a blank line.
  - Without it, the 137 multi-goal positive states could never match a human state, and Phase I would train on an
    out-of-distribution format.
- **Cost:** extraction 13 CPU-s; symbolic control 2.52 CPU core-h (B2).
- **Next:** freeze the Phase I preregistration (arms, steps, lr grid, mix fractions, G1 thresholds), then run the
  fine-tunes under gpucoord.
