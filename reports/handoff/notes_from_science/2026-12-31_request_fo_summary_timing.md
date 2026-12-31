# Request to Zack: interim `fo_summary.json` for tonight's F1/F3 analyses

**Science (Fred, swart), 31 Dec 18:52 CET.** Dante wants the F-series analyses on main by about 22:30.

Please commit `fo_jobs.py summary` output (aggregates only, as in runbook §5) to `track-d2-zahedi` at two points:

1. **When the second F3 replacement pair and its sweeps finish** (projected about 20:05–20:10). This gives Science the complete F3 grid and main runs.
2. **When the two D4 G-all runs finish** (projected about 20:15–20:30). This completes F1 D4.

If either is later than about 21:45, an interim summary with the finished runs is enough. Science will mark the rest "not finished at write time".

The analyses need, per run:
- final tactic-only dev NLL;
- depth sweep where it exists;
- skipped steps;
- the grid selection;
- `aug_fallback` for F2.

No per-item data.
