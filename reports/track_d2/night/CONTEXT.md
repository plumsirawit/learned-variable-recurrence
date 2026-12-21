# How much context does verification need?

[Aggregate results](context.json) · [Scope and controls](PLAN.md) · [Private receipt reconciliation](../../../track_d2/context_report.py) · [Base population](V4.md)

**Keep the trusted prefix in the verifier.** With the same imports alone, 85 of 7,755 approved human proofs reproduced the intended internal theorem, tracked references and axioms. A further 24 closed a different structural target. All 109 closures passed a separate Lean CLI invocation with printed axioms. Counting successful compilation alone would include the 24 changed targets.

| Detached proof outcome | Prior local theorem reference observed | Other | Total |
|---|---:|---:|---:|
| Matched | 0 | 85 | 85 |
| Structural target changed | 0 | 24 | 24 |
| No qualifying declaration | 225 | 196 | 421 |
| Probe error | 3,915 | 3,310 | 7,225 |

For every approved v4 supervised proof, the original declaration with its earlier file context had already passed the pinned same-name and fresh-name checks. In the [detached variant](../../../track_d2/context_check.py) use the parser's exact import boundary, explicit public visibility in module mode, a fresh name and the original body. No preceding commands that establish variables, namespaces, local notation, options, instances or earlier facts. The first 32 pilot calls were invalid for measurement because default private visibility could hide a successful proof. The corrected 128 include all 32. Seven controls and a second process guard positive results. A missing qualifying declaration can reflect name resolution, admission or proof checks. Process errors are aggregated and do not establish a particular cause. Prior references are the earlier directly observed theorem edges. Other dependencies can still be required.

## Before a proposed action

The 3,289 eligible complete tactic chains have an independent full-proof display of the first goal. For each, run another Lean process that receives the prefix through the declaration head, including the original whitespace, and **no proof body**. The [instrument](../../../track_d2/Initial.lean) appends a fixed failing `by skip`. Require clean previous commands, a single unsolved-goals error at the target command and a single tactic information event at the exact byte span. Read the goal from that event. Do not parse the diagnostic as a goal or count any probe as a proof. Check the declaration name, goal count and formal display filter. Compare stripped display hashes at fixed width. Six controls cover scope, names, changed goals and errors. The reduced variant adds two section-variable controls.

| Input to verifier | Same initial display | Different display | Error |
|---|---:|---:|---:|
| [Earlier file and statement](../../../track_d2/initial.py) | 3,289 | 0 | 0 |
| [Imports and statement](../../../track_d2/detached_initial.py) | 41 | 54 | 3,194 |

The first comparison includes all 1,665 multi-step chains. It yielded only 3,288 distinct displays for 3,289 distinct structural targets. Of the 41 matches on imports alone, 30 failed the detached proof check. Nine structurally matched detached proofs had different printed initial states, and one had an initial-probe error. The two tests also use different name policies. Never infer theorem identity from display equality or require identical displays as a substitute for internal comparison.

**Practical decision.** A proof-action server can recover a reference initial display without the answer on this selected population. Retain structural type, full name, source boundary and environment pins for acceptance. Keep the raw prefix, displays and diagnostics private. No additional context is admitted into the tokenizer or model. A future reviewed formal state representation could address missing hypotheses for the student. This experiment measures transport and observation only. It measures neither student solvability nor unseen performance.

## Reproduction

Use the [private environment](RUNBOOK.md) and fresh destinations only. Build `track_d2.header_build` and `track_d2.initial_build` first. Check the source and executable pins before processing. Run each pair in order. Abort on drift.

```bash
for part in pilot rest
do
    timeout 3360 python -m track_d2.context_check "context2_$part" 12
    timeout 3000 python -m track_d2.initial "initial_$part" 8
    timeout 1700 python -m track_d2.detached_initial "detached_$part"
done
timeout 120 python -m track_d2.context_report
```

The first development build of the unsolved probe used a Lean reserved identifier and failed before data access. The corrected binary is pinned. Preserve invocation-specific timing digests separately. Expect matched counts and membership on a healthy pinned host, not identical digests for records containing real elapsed times.
