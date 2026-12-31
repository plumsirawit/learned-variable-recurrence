# Sequential observation of formal proof prefixes

[Independent replay](boundary.json) · [Paired cost](cache.json) · [Prior context controls](CONTEXT.md) · [Synthetic import checks](axiom_control.json)

## Result

All 5,293 actions from 1,665 approved multi-step proofs had the expected displayed goal and count **before** supplying the next action to Lean. These included 3,628 later boundaries, 1,665 final-action boundaries and 451 observations with multiple open goals. These categories overlap. There were 5,277 distinct display hashes. This test covered only complete, previously verified tactic chains on training assignments.

| Replay mode | Work processes excluding controls | Elapsed seconds | CPU seconds | Observations per elapsed second |
|---|---:|---:|---:|---:|
| New process for every action | 5,293 | 675.23 | 7,837.56 | 7.84 |
| One private process per theorem | 1,665 | 222.57 | 2,572.99 | 23.78 |

This is **3.03×** higher observed throughput with 12 workers per mode. Timings include preparation, controls and pilots, summed separately for each mode. Runs overlapped on disjoint core sets for part of the experiment. The comparison uses the same event population in different order and shares filesystem cache. It has no randomization or confidence interval. It cannot forecast arbitrary model-generated search.

## Mechanism and limits

[Cold probe](../../../track_d2/boundary.py) truncates a trusted Lean file immediately before each recorded top-level action. The fixed `skip` leaves a deliberately unsolved goal. Compare the syntax position, parent binding, goal count and stripped display at width 120 with the independently recorded complete-proof trace. Require earlier commands to have passed and the last command to fail in the expected way. The probe never certifies a theorem.

[Sequential probe](../../../track_d2/cached.py) sends only the prefix through the first action boundary and waits for its response. Send the next increment only after the previous observation. Never send the final action. Preserve the frontend state immediately before the theorem, then re-elaborate the partial theorem from that state at each boundary. Never share a worker between theorems. A [separate reconciliation](../../../track_d2/cache_report.py) checks the exact prefix, goal count, rendered hash and corresponding complete-proof evidence on every row. No changes of model input or release lineage.

The driver knows the human action boundaries. Earlier file context is supplied only to the pinned, trusted compiler. Each earlier action is an exact slice of the approved source chain. Upstream authorship review remains incomplete. No untrusted syntax, new retrieval material, external teacher or evaluation set. These timings exclude the final proof, independent acceptance and search. A future search runner needs isolation, independent structural target and foundation checks, deadlines and a separate trusted acceptance process. Never treat display equality, no remaining goals or a cached observation as proof acceptance.

## Import compatibility

[Ribeiro f7472d2](https://github.com/plumsirawit/proto-lean-corpus/blob/f7472d2/docs/track_e/STATUS.md) reports a Lean 4.24 public-interface issue. The installed 4.37.0-rc2 implementation includes a persistent imported-axiom extension. On two independently compiled sets of private synthetic modules, the CLI and structural probe both passed the direct and transitive sound controls and exposed the unsupported foundation in their paired negatives. This covered module and legacy consumers, eight pairs per run. The [fixture](../../../track_d2/axiom_control.py) uses Init plus synthetic files only. Keep compiler versions and receipts separate. This does not clear any real import or earlier version.

## Reproduction

Use the [private runbook](RUNBOOK.md) and private fresh destinations. For timing, redirect GNU time with `-v` to the corresponding `$N/<label>.time` file, using each argument below as the label. Keep previous paths immutable. Do not run the historical profile on a changed runtime.

```bash
python -m track_d2.boundary_build
python -m track_d2.cached_build
for part in pilot rest
do
    /usr/bin/time -v -o "$N/bound_$part.time" timeout 3500 python -m track_d2.boundary "bound_$part"
    /usr/bin/time -v -o "$N/cache_$part.time" timeout 2200 python -m track_d2.cached "cache_$part"
done
python -m track_d2.boundary report
python -m track_d2.cache_report
python -m track_d2.axiom_control axpilot
python -m track_d2.axiom_control axreplica
```

This serial procedure compares content. Wall times will differ. The paired run used cores 0–11 and 12–23 respectively. Private receipts bind both analyzer sources, executables and the independent chain census. No command authorizes training or student scoring.
