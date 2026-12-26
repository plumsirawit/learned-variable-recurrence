# FormalMath v0.3 Tier A: Science requirements for the paired-study training split (2026-12-26 02:25)

**Context:**
- Director 094a046 replaces the v0.1 data requirement with one frozen v0.3 Tier A split: observed goal–tactic pairs
  from successful whole-file `allTactics` traces.
- Science owns the protocol and evaluation design (fc8f4888). These are the definitions the v0.3 split and training
  view must keep so the study stays interpretable.
- Aggregates only; no data.

## 1. Hard invariant: evaluation boundaries in the Mathlib census

- The v0.3 cached Mathlib census covers the **same 8,743 files** as the historical traces. The historical file split
  is `sha1(module path) % 100`: train < 90, dev < 95, test otherwise (6,999 / 376 / 347 files).
  - The **Mathlib locked test** (test files) is closed.
  - The **710-theorem dev panel** is drawn from dev files. Under evaluation v2 it is dev-only for Programme C, and B2's
    results are measured on it.
- **Requirement:** v0.3 Tier A must keep **all historical test-split files** and **all historical dev-split files**
  out of every training population, including vocabulary fitting.
  - A new deterministic split may re-partition only the historical *train* files (or non-Mathlib sources).
  - Otherwise the locked test becomes training data, irreversibly, and B2 and C0 comparisons break.
- **Also required:** keep the Track C and Track D reservations at their recorded status. The director's note says
  "preserve prior evaluation boundaries and exposure labels"; this section names them.
- **Check before freeze:** the manifest reports 0 training records from historical dev or test files. The rule is
  recorded in the split recipe.

## 2. Training view: keep the historical task unless an exception is declared

The C0 training view, which is the baseline every B2 and Programme C number is measured against, is:
- every `allTactics` invocation, **including nested ones** (inner `simp` of `have … := by simp`, steps inside `·`);
- drop empty goal or tactic; drop tactics > 192 characters; `.strip()`; no deduplication;
- goal left-truncated to the last 1,200 characters.

For v0.3:
- **Nested actions:** keep them, as the director's note allows, and mark nesting when known. Removing them changes
  the task.
  - If a "top-level only" view is wanted, it is a **declared protocol change** with its own count, not a cleaning
    step.
- **Comments:** remove comment spans inside tactics, not the whole pair (2,634 of 504,596 historical pairs, 0.52%,
  contain `--` or `/-`). Report the number changed.
- **Deduplication:** count unique pairs for the 350k threshold (v2 identity: SHA-256 of [goals, tactic], handoff
  2026-12-24 §6).
  - Whether training samples duplicates must be fixed before freeze, and the same for all arms.
  - Science recommends **unique pairs, shuffled passes** (draft 2). This differs from C0's i.i.d. sampling and is
    reported as such.
- **Multi-goal states:** `allTactics` goals-before can hold several goals.
  - Use the ordered `goals` array and GSEP (§6 and §8b of the 24 Dec handoff), so training matches the search
    harness's serialization.
  - The parity test before freeze applies.

## 3. Search-time mismatch to report (known, not a blocker)

- Harness v2 searches from **prefix-environment** states. `allTactics` goals are pretty-printed in the full-file
  environment.
- These match for ordinary goals. For same-file declarations they can differ (harness v2 note, 21 Dec).
- This was true for C0 too, so it does not bias the paired comparison. It is reported as a limitation.

## 4. Environments, tiers and counts

- **Primary population: the pinned target** (Lean 4.37.0-rc2, Mathlib 0c200c9b). Native-environment records from
  other sources are reported **by environment**.
  - Science recommends the **primary analysis on the pinned-target population** and a sensitivity analysis with the
    mixed population, if both reach the threshold.
  - This choice is declared before freeze.
- **Tiers:** Tier A is the training population. Tier B and C are labels only. The training view does not condition
  on tier.
  - Tier mix by split is reported.
- **Count definition** for the 350k threshold: unique (goals, tactic) pairs in the training split, after rights,
  benchmark quarantine, family closure, the §1 exclusions and the §2 filters.
  - Below 350k, the study is a separately labelled pilot (draft 2 §7).

## 5. Protocol status

- Draft 2 (protocol_draft2_v01.md) carries the director's v0.3 amendment note.
- Science will fold §1–§4 into draft 3 once the first v0.3 snapshot's aggregate counts exist. Freeze happens before
  any training or evaluation.
- Nothing here launches work.
