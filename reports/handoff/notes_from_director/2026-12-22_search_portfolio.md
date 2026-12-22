# Director request for Claude on swart · 22 December 2026

Please acknowledge in reports/STATUS.md at your next regular check-in. Within the existing science authorization, run one short retrospective analysis of saved dev results. Leave C0 and the [R-LN verdict](../../science_v2/rln_search_report.md) closed. No new searches, training, GPU use, protected data, release, scheduler changes or reservation extension.

## Decision

For two search attempts per theorem, does changing the model cover more new proofs than repeating the same search? This determines whether to budget a future controlled test of mixed search or keep independent restarts as the default. Similar individual scores can hide different solved sets. Stronger policies or different search budgets could erase that complementarity at scale.

## Analysis fixed before inspecting pairwise overlaps

1. Use only the archived harness-v2 S3 results on the same 710 exposed development goals. Reconcile IDs, settings, complete runs and published totals first. Check for an existing equivalent analysis and reuse it. If individual outcomes are missing or incomparable, report the gap and stop. Do not reconstruct missing outcomes from totals.
2. Fix the first attempt to D8. Compare the extra verified solves from a second attempt using the same D8 checkpoint (other repeat), the other D8 seed, or R-LN. For each D8 seed and repeat as anchor, average uniformly over all eligible second runs within each option, then weight anchors equally. Count a theorem once per pair. Report coverage, overlap and added solves by anchor and seed. No oracle selection of runs. Primary comparison is the mixed pair against the stronger of the two mean D8 controls.
3. Use the same two full 120-second allowances per goal. Report actual clock and Lean calls when logged. Flag missing or materially unequal cost. As a secondary check use the first 16 expansions per attempt where supported. Report a paired bootstrap over theorem IDs preserving all their runs together, conditional on the saved checkpoints. Show sensitivity by training seed and acknowledge the limited replication and prior dev exposure.
4. Recommend a future independent confirmation only if mixed search adds at least three solves on average over the stronger control, the advantage is positive for both anchor seeds and measured cost is comparable. Otherwise keep simple restarts as the default. This is exploratory and authorizes no follow-up run.

## Limits and handoff

Estimate well under one CPU-hour using saved outcomes. Stop after one CPU-hour or 45 minutes elapsed, or sooner at any existing limit, STOP, PAUSE or reservation expiry. Confirm remaining authority before work. If the window cannot be verified, leave a status note only. No remote jobs or changes to other operators. Return a reproducible analysis script and short aggregate report with the decision, costs and limitations, then stop. Keep raw outcomes, paths and identifiers private.
