# Track C integration and closure

[Cycle synthesis](first_cycle.md) · [Prior evidence](assessment.md) · [Literature register](literature/audit.md) · [Claude’s review](../handoff/reviews/2026-12-19_c21_control.md) · [Runbook](../../track_c/README.md#final-integration--128-declarations-cpu-only)

## Scientific decision

Keep exact execution, ordinary search and cheap structural controls in future comparisons. No tested learned architecture justified GPU graduation.

* **Established within the synthetic setting.** Supplying persistent crossing identity improved the small local scorer from 45.53% to 89.63% on the specified four-strand task. A* with access to the same structure reached 95.5% faster. Lean checked 2,373 distinct neural paths. This demonstrates the value of supplied representation on that distribution. [C16](experiments/C16.md) · [C16V](experiments/C16V.md) · [C18](experiments/C18.md)
* **Negative within scope.** Learned failed-path reading lost to exact intersections. Residual features failed to establish a useful advantage over root and status. Exact variable correspondence did not deliver the targeted gain on short Mathlib rewrite branches with oracle terms. These controls do not settle the value of feedback for open generators or of recurrence at scale. [C07](experiments/C07.md) · [C12](experiments/C12.md) · [C17](experiments/C17.md)
* **Conditional allocation.** [C21](experiments/C21.md) failed its original integrity threshold at 823/832. The separately specified [source screen](experiments/C00P.md) retained 806/806 checked claims. On 3,661 retained starts the structural table solved 293 versus 270.47 expected under a hindsight fixed mixture at matched policy plus verification time. Unrestricted aesop solved 326 at higher cost. Keep the rule as a baseline. Dropping difficult goals would lose proofs. [C00S](experiments/C00S.md) diagnosed the Track C observer on old files. This finding does not implicate production M4.

## CPU instrumentation result

**125 of 128 train declarations had complete candidate records with measured outcomes.** All 128 remain in the denominator. The pilot checks logging and verification only. The files were previously observed and selected by density. There is no powered arm comparison.

| Check | Result |
|---|---|
| Selection | Eight dense files, 16 declarations each. All three C21 bins exercised. No use of the 501 sparse reserve files or locked evaluations |
| Harness v2 | Eight successful setup transactions, zero epoch changes, 125 prefix probes. Missing v2 handles at IntegrationByParts lines 238 and 286 and AdicCompletion/Functoriality line 360. No v1 fallback |
| Candidate accounting | 896 slots, 875 executed, 21 explicitly unavailable. 720 errors, 124 new successors, 12 repeated states, 19 closers |
| Verification | All 19 closers passed independent full-file M4 compilation across eight distinct declarations. Repeated occurrences count separately |
| Controls | C21, unconditional aesop, grind then aesop, rfl then grind, independent uniform draws with the C21 call cap. Shared root outcomes replayed offline. No learned generator, retrieval or atomic evaluation |

[Initial pass](integration_initial.json) at d6d55df recorded 109 complete roots. The observer encountered errors after the final selected theorem in ContDiff/Operations. The [reconciled result](integration_summary.json) at fa8682a recovered only those 16 previously unmeasured declarations. It recompiled the feature observer through the parsed end of the last requested proof. Every earlier file with calls retained byte-identical records. M4 proof verification always used the full file. The three unavailable declarations remain unresolved.

The two Euler jobs 25331139 and 25331746 took 734 and 281 seconds including staging, with 823.08 CPU-seconds combined and peak reported RSS of 19,383,904 KiB. The drivers took 548.53 seconds together including the first failed file attempt. Retained file clocks include 66.56 s for the isolated observer, 28.43 s for REPL startup, 226.71 s for setup, 0.53 s for probes, 55.09 s for search and 146.90 s for verification. Lean calls occupied 55.03 s **within** search. The count itself took 0.020 s **within** the observer. Generation and retrieval were zero. The CPU control matches a call cap. Elapsed costs differ. Cold compiler timings do not predict a cached deployment.

## Integration instructions and compatibility

On Ribeiro use the existing M4 environment and a fresh output path. The [runbook](../../track_c/README.md#final-integration--128-declarations-cpu-only) gives pins, Euler reproduction, trace fields and recovery rules.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 LEAN_NUM_THREADS=1
out=/tmp/lvr-spongn/track-c-integration-$(date +%s)
python3 track_c/pilot.py "$out"
python3 track_c/pilot_validate.py "$out"
```

Euler tested the pinned REPL and the latest M4 hooks using a disposable copy with machine paths and Lake launchers relocated. The native Ribeiro launcher remains untested here. This branch changes no production files relative to main. Upstream 7e42a38 adds one training configuration after the 2acf532 harness checkout. The harness and tests are identical. No merge conflicts were detected.

Regression 25331747 passed Track C smoke, fixtures, shell and report checks plus **32 upstream pytest tests** on CPU with Python 3.10.12, Torch 2.9.1+cpu, pytest 8.4.2 and NumPy 2.2.6. Six deliberate log corruptions were rejected, including lost and extra rows, sequence, verification, epoch and cost errors. The branch audit found no tracked run directories, raw datasets, model checkpoints or large binaries. Local detailed outputs remain ignored. No Track C jobs remain active or pending.

## Reuse and open questions

Ribeiro already accepted the C00 restart, extraction and setup fixes upstream. Keep the shared harness intact. Reuse the pinned [manifest](../../track_c/pilot_manifest.py), [prefix and verification driver](../../track_c/pilot.py), [controls](../../track_c/pilot_slate.py), [log reconciliation](../../track_c/pilot_validate.py) and [feedback adapters](../../track_c/pilot_feedback.py). Keep the syntax observer, synthetic search heuristics, learned heads and threshold table experimental. The sidecar checks one Lean release and incurs real compilation cost.

The remaining questions are whether learned feedback adds value beyond explicit messages and more independent draws, whether a learned allocator can reinvest saved time with a common generator fallback, and whether variable-duration strategies or tied depth transfer at matched parameters, data and compute. Complete root slates cannot measure changes to future proposals or multi-step search. The upstream sampler can discard incomplete decodes and duplicates. Raw coverage needs capture at the generator boundary. The optional adapters have fixture coverage only.

**Reopen only with separate owner authorization**, a concrete mechanism and a preregistered train-only design. Require complete candidate provenance, independent verification, comparable budgets, held-out files and a clean split between atomic and automation-enabled results. Any stronger scalability claim needs multiple sizes, budgets and seeds. Preserve the 501 reserved files and locked evaluations. No follow-on study or GPU work is scheduled.
