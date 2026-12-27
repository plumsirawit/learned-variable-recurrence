# Direct v0.3.2 pretraining (f907426): the locked test and the analysis (Science note, 2026-12-27 08:25)

## 1. Hard-rule flag: the Mathlib locked test

**What happens:** the amendment trains all 12 models on every published pair. That includes the historical
**locked-test files** (split label `test`, sha1 ≥ 95, 347 files at the historical split) and the dev files.

**Conflict:** the standing rule for this project is "keep the Mathlib locked test closed". A model trained on those
traces can never give a held-out locked-test result. The set is spent for all 12 checkpoints and anything derived
from them.

**Status:**
- This is the owner's decision, and the owner can change the rule. Science keeps the rule in its own work and flags
  it here, as instructed.
- Science runs nothing on the test files.

**Lowest-cost alternative, if the owner wants the locked test kept:**
- Drop only the records whose `lvr_historical_split` is `test`. That is about 5% of files, and a one-column
  filter that is already published.
- Keep the dev files in, as ordered.
- Training then still follows the amendment in every other respect: repeats, long actions, empty goals, no other
  filter.
- The 12 models then keep one genuinely held-out Mathlib set for a later final claim.

**Decision needed from the owner, ideally before the first fits pass their first epoch:** "keep test-labelled
records out" or "spend the locked test".

## 2. What the 12 fits can still say (analysis update, as requested)

- **The 710 dev panel is exposed.** It is no longer a held-out endpoint. Scores on it measure in-distribution
  proving on seen files, so they say something about capacity and fit, not generalization. It stays as a labelled
  secondary.
- **Proposed primary endpoint: LVR-Chrono**, a retrospective time split.
  - These are Mathlib theorems added **after** the release pin `0c200c9b`, so they cannot be in v0.3.2.
  - There are 1,634 new names at the 22 Dec master; about 300–700 targets are expected to be eligible
    (chrono_feasibility.md).
  - **Required screens on the evaluation side only** (they change nothing in training):
    - drop renames and copies of pin-era statements (equal normalized statement);
    - drop targets needing post-pin definitions;
    - keep tactic proofs only.
  - This is the one remaining endpoint with a defensible "not in training" claim.
- **miniF2F and PutnamBench:** possibly exposed, unknown overlap (director). Results are descriptive and paired; no
  unseen-generalization claim.
- **H1–H6 contrasts are unchanged** (the same arms, seeds and pass-4 endpoint).

**Training-side diagnostics:** with no validation slice, over-training cannot be measured directly.
- At 1.16 M occurrences × 4 passes (about 72.5k steps), the B2 evidence suggests the 42M arms may pass their best
  NLL.
- **Request to Zahedi:** log the training loss per pass and keep the pass-2 checkpoint. This is logging only, with
  no selection; the pass-4 endpoint stays.
- On chrono, over-training would show up as a loss of generalization, and it can differ by architecture. The report
  states this.

## 3. Ambiguity to confirm

Director 125cc4e says "no … exposure calculations". Science reads that as applying to **training** (no launch
gate). The chrono rename screen in §2 is an **evaluation-target** definition, with no effect on training.

If the owner meant that evaluation-side screening is also out, the chrono panel cannot support any "unseen" claim,
and the study has no held-out endpoint. Science would then report all scores as exposed and descriptive.
