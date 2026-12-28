# Open-weight calibration pilot: analysis plan

Frozen 2026-12-28 23:31 CET, before any pilot search. The protocol is fixed by director note `de5fdff7` §3 (`reports/handoff/notes_from_director/2026-12-28_registry_lookup_batched_openweight_pilot.md`). The executor is Prover-Euler, and the pilot never delays C1.

## Analysis plan

This pilot is **descriptive calibration only**. It has no hypothesis test, no p-value and no contrast. It cannot change any Programme C conclusion, because a public 7B prover may have seen benchmark-like data.

**Reported for miniF2F Valid at seed 41 (244 problems, denominator always 244):**
- verified solves at @1, @2, @4 and @8 expansions, as counts and percentages, with Wilson 95% intervals;
- tactic timeouts, verification failures and infrastructure errors;
- searches per GPU-hour, total GPU-hours and CPU-hours;
- the recorded maximum tactic length.

**Comparison, set beside but not tested:**
- the 12 recorded Programme C seed-41 Valid cells, which range from 33 to 46 verified at @8 (13.5–18.9%);
- the overlap of solved problems with the union of those 12 cells, as a count only;
- the number of problems the 7B model alone solves, also as a count only.

**If the budget or the 4-hour window cuts the run short:** the cell is reported as partial, with attempted and verified counts and no percentage. Partial cells stay out of the comparison.

**Optional PutnamBench sample (50 problems):** reported as attempted, solved, verified and verification failures only. PutnamBench stays dropped from Programme C, so these counts are informational.

**Public git:** aggregates only, with no per-problem outcomes.
