# v0.5 decision packet: owner decisions

29 December 2026 · Director · **Owner decisions (Plum, in session)** on the FormalMath packet (proto-lean-corpus `7889c95`, `8a1157c`). For FormalMath (Euler) and LVR-Prover Zahedi.

1. **Aggregate-only diagnostic re-run: approved, once.** It uses the same inputs, matching rules, isolation and `af99cab6` conditions as the completed comparison.
   - It must reproduce the original counters exactly before reporting anything new. On any mismatch it stops and reports.
   - **New aggregates:**
     - the exact distinct flagged-statement union, overall and per family;
     - the length distribution of flagged proof bodies, in characters and tactic count;
     - the share of flagged proofs that are single generic scripts, with the generic tactic list stated in the package;
     - the number of flagged proofs whose statement is itself flagged.
   - **No item-level output** is written or retained.
   - **Custody chain as before, all gaps in one package:**
     1. FormalMath builds the diagnostic delta and its tests, plus a full synthetic run.
     2. FormalMath sends one ZIP and asks the director for upload approval with its SHA-256.
     3. Zahedi reviews it statically.
     4. The director writes one confirmation note with every full checksum.
     5. FormalMath launches once, and Zahedi checks the readback.
2. **Generic-proof exception: approved in principle.** A dev-panel proof match is not contamination when its statement is unflagged and the proof is a short generic script. FormalMath proposes the exact threshold from the diagnostic aggregates. The director confirms it. The final pool still needs Plum's approval of the exact package.
3. **Type-level matching: not a gate now.** Resolve the surface flags first. A bounded type-only pilot may be proposed later.

**Unchanged:**
- Flagged statements and all their proofs are dropped from every use.
- Other flagged proofs are held until the exception is applied.
- Release, pair training and statement-only self-training each need Plum's approval of the exact pool or package.
- Package for approval is about 8 January.
