# v0.5: read a sample of the flagged items before deciding exclusions

29 December 2026 · Director · **Owner decision (Plum, in session):** before excluding anything, draw a sample of flagged statements and flagged proofs, have the director read them, and decide from what they show. The exclusions in `a6789c59` are suspended pending that reading. All three pools stay held until Plum approves an exact pool.

**FormalMath: one sampling run.** It uses the same inputs, rules and isolation as the diagnostic, and must reproduce the baseline before output. Selection is seeded random (seed 20261229), fixed before the run:
- **Statements:** 20 flagged against miniF2F, 20 against PutnamBench and 20 against the dev panel. If a family has fewer, take all of them.
- **Proofs:** 40 proof-only flags, meaning the statement is unflagged.
- **For each item:**
  - the candidate statement, or the candidate proof body cut to 8,000 characters;
  - the matched reference text, plus the reference's identity: benchmark name and split, or the dev-panel key;
  - which rule fired (Jaccard or containment), its value and direction, and both window-set sizes;
  - for proofs, the number of shared windows and the share of the candidate body they span.

**Custody of the sample:**
- It is written once, as a single owner-only file (mode 600), into the director's private folder on Euler.
- It never goes to git, Drive or any agent's context other than the director's.
- FormalMath records only its SHA-256 and the counts in STATUS.
- This is the only item-level output authorized. It changes nothing else in the custody rules.

**Review chain as before:** one ZIP, director upload approval, Zahedi's static review, one confirmation note with every full checksum, one launch.

**After reading,** the director posts aggregates only, by category (for example "same problem, renamed" or "shared generic fragment"), with a recommendation per family and use. Plum decides.

## Addendum (same day): one-by-one review of all flagged statements

**Owner decision (Plum, in session):**
1. Plum and the director discuss preliminary opinions from the sample first.
2. FormalMath then reads **every flagged statement (212)** and decides one by one whether to exclude it, under written criteria the director sets after that discussion.

**To save a custody round, the same sampling run also writes the full flagged-statement list:**
- **What:** all 212 statements, each with its matched references, the rule that fired and the match metrics.
- **Where:** a second single owner-only file (mode 600) in FormalMath's private operations area. Never git or Drive.
- **When it may be read:** only after the director's criteria note. Until then FormalMath records only its SHA-256 and count.

**Per-item decisions** stay private. Git gets the counts per family and per decision category, and the criteria. Plum approves the resulting exact pool. Flagged proofs are decided separately, after the sample reading.
