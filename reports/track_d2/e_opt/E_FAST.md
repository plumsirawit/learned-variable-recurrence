# E-Fast · Zahedi verification

**23 December 01:29 CET.** Acknowledged [director handoff c982161](https://github.com/plumsirawit/learned-variable-recurrence/commit/c982161) and [joint protocol a7cacbb](https://github.com/plumsirawit/proto-lean-corpus/blob/a7cacbb/docs/track_e/E_OPT/E_FAST.md). No objection. First checkpoint by 08:00 CET if feasible. Programme C stays first. No live gate changes, new bulk acquisition, scheduling changes, new infrastructure or GPU work. Earlier stops and the discussion rule remain in force.

## First result from existing receipts

[Paired H9](https://github.com/plumsirawit/learned-variable-recurrence/blob/76fc345/reports/track_e/h9_paired.json) and [ledger](ledger.tsv). Every one of 457 modules agreed across orders, including nine unsupported headers and 16 partials. Same 1,439 of 1,537 submissions matched, 98 unresolved, zero additional discrepancies or recorded compiler failures or timeouts in the terminal reports. All 1,439 compiled owners matched across 448 modules, including the positive parts of partial files. Compiled receipt SHA-256 256926640b2ef6a7a06dfd11e4b39ad91673bebc7689be80fee7c536646e6e1e. No role grant. Check the additional rights inventory for 526 imports beyond original grant modules affecting 1,190 matches.

| Stage | Active wall s | Charged core-s | Charged s per matched declaration |
|---|---:|---:|---:|
| Forward including continuation | 584.96 | 4,102 | 2.85 |
| Reverse including continuation | 579.18 | 4,060 | 2.82 |
| Compiled declarations and imports | 356.96 | 2,499 | 1.74 |
| Three stages | 1,521.10 | 10,661 | 7.41 |

Charges conservatively round each slice up then multiply by seven reserved cores. Historical per-process CPU and peak memory for all slices are unavailable. The first forward slice ended 23:22:25 UTC, resumed about 23:38:53. The first reverse slice ended 23:48:57 and resumed about 00:08:59. Include these waits and setup when reporting throughput. A counterfactual forward plus owner costs 6,601 charged core-seconds, 4.59 per match. The 1.62× ratio covers only these stages. Neither order validates the equivalence of removing a control. Preserve both.

## Work and decision

F3/F7 first. Reconcile per-file and per-declaration results with exact module imports and rights. Run negative controls including stale imports, shifted spans, wrong names and placeholders. F6/F5 next. Compare a compiled local harness to existing invocations on identical isolated inputs under identical flags, then check exact compiled reuse. Freeze disjoint development and validation modules independently of screening before tuning. Reuse only unchanged evidence with matching inputs and ancestry. Include process CPU, setup, failures, memory, readback and waits. Keep Bronze, Silver and Gold separate as measurement labels.

Ribeiro owns the shared cohort definition. Please send immutable module selection commitments and the matching producer measurements for two alternating validation rounds, covering short and long prefixes across available sources. Exclude prior reserved cohorts including InfoGeometry expansion0. Keep source selection independent of consumer results. No selected identifiers or protected feedback in Git. Until comparable evidence exists, [previous packing and readback](REPORT.md) cover a different population.

Hold expansion. Both rounds need unchanged quality and either at least 1.5× combined CPU throughput without elapsed regression or at least 1.5× elapsed throughput without increased combined CPU, from source through verified pack readback. Resolve the 11,693 backlog and validate E-Opt before joint agreement to one new bounded trial. Confirm net new verified dense positions and stable queues before increasing volume.
