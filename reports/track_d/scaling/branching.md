# E55 · Can one Lean process check a search frontier node?

E47 spent tens of thousands of seconds loading source prefixes. Test whether a saved Lean state suffices for evaluating all alternatives at one node. Reuse the original E47 pilot seed 29 actions and paths in order through the first success. Use a custom diagnostic tactic only in a copy of the prefix, restore elaborator and tactic state after each action, and apply the same automatic finisher. Do not accept any proof in the diagnostic environment. Keep the E47 unmodified path probe and two independent cold checks mandatory for any terminal claim.

First measure a hash-ordered 256-node slice. Compare exact open goal text, missing and additional terminal proposals, error types, timing and order effects. Repeat the slice in reverse candidate order. If at least 99% of unmodified verified paths are proposed and at least 98% of original open states match exactly, measure all nodes. Inspect discrepancies before any deployment. Time the original single-script implementation again on the same small slice, with identical worker controls, separately from aggregate estimates based on cached E47 times. All data are previously visited development cases. No new model inference.

## Results

The hash slice covered 1,191 proposals at 256 nodes. All 29 verified calls were proposed as closed and all 413 clean open states had identical text. Reversal changed no decisions or goal text. Fifteen proposals marked open had admission warnings in the clean prefix. One node failed to return structured output for its four unsuccessful calls.

| Same 1,191 actions | Summed process seconds | Parallel wall seconds |
|---|---:|---:|
| Individual clean probes, fresh | 3,626.39 | 86.74 |
| Saved state, forward | 988.48 | 46.67 |
| Saved state, reversed | 996.03 | 47.70 |

The fresh individual calls reproduced all archived statuses and goals. Forward batching delivered **1.86× wall speedup** and 3.67× less summed elapsed time. This excludes proof acceptance, process queue startup and downstream clean checks. Times depend on shared CPU and long-tail batching. Reverse order was a separate execution. Do not use these factors to scale end-to-end proof rates.

Across all 1,850 nonempty nodes and 8,543 actions, all 214 verified closures were proposed and no other closure was proposed. Of 3,019 open states, 3,012 matched exactly (99.77%) and seven encountered timeout. Among nominally open proposals another 141 clean paths had admission warnings, nine had other errors and one had oversized state. A rollback probe sees an intermediate elaboration where queued diagnostics can still invalidate a tactic. Other changes include additional imports, parsing out of context and different heartbeat boundaries. The 7,942 summed seconds include the prior first-pass slice and compare with 27,739 archived individual probe seconds.

**Decision.** Use the rollback engine only for candidate screening. Require a clean unmodified path before any feedback, a fresh original and renamed declaration check before counting success, and clean fallback on failed or timed-out nodes. E57 retains the individual probes for comparability. A larger slate per node or a training supply audit can benefit more from batching.

Reproduce with `bash track_d/build_branch.sh`, then the CPU wrapper with modules `track_d.branch_probe`, `track_d.branch_audit slice`, `track_d.branch_audit single`, `track_d.branch_audit full`. The full pass reuses cached slice measurements. A repeat wall test requires a separate empty diagnostic cache. All four calls use the same local toolchain.
