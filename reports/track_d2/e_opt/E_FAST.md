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

## 23 December · Local validation

**Keep both passes. Take native replay into the joint comparison in shadow only.** No live role grants. [Historical H9 import audit](fast_closure.json) verified source and compiled checksums for all 1,028 project modules in the actual closure, including the 526 supplemental paths. The previous review records 86 explicit notices, 62 supplements and 880 inherited. This resolves inventory correspondence. Confirm the actual candidate role and ancestry separately. It took 13.99 s and 14 charged core-seconds. Existing paired positives alone cannot establish that removing reverse replay is safe.

[Freeze 814f270](https://github.com/plumsirawit/learned-variable-recurrence/blob/814f270/reports/track_e/fast_plan.json) selected four development and eight disjoint validation modules across two sources with short and long prefixes, conditional on existing builds. [Development](fast_dev.json) matched 32 of 39 attempts on both arms. [Validation](fast_validation.json) matched the same 45 of 51 in all four executions. Six had no replay request. No substituted slots, errors, unsupported files or timeouts. No new data counted. Each pair had identical requests, completion, proof records, identities and errors after the one diagnostic adjustment below.

| Round and order | Mode | CPU s | Wall s | CPU s per replay match | Paired CPU throughput |
|---|---|---:|---:|---:|---:|
| 1 first | interpreted | 30.330 | 30.370 | 0.674 | reference |
| 1 second | native | 16.863 | 16.896 | 0.375 | 1.80× |
| 2 first, reversed modules | native | 16.805 | 16.840 | 0.373 | 1.86× |
| 2 second, reversed modules | interpreted | 31.276 | 31.317 | 0.695 | reference |

The 1 s replay target held for both. Neither met 250 ms or 100 ms. These are single-stage rates. No claim on verified end-to-end CPU. Validation took 133.27 wall seconds, 133.08 CPU seconds and 134 charged core-seconds with 1,598,824,448 bytes peak memory across the service. Use cgroup CPU including isolated descendants. The Python wrapper counters miss descendants. Shared setup, negative controls and readback took 14.85, 7.25 and 15.74 wall seconds. One serial worker, warm local files, no intentional queue between arms. Host page cache was uncontrolled. Development finished at 00:38:50 UTC and validation started about 00:39:59 UTC. Shared runtime rehash after the last replay took another 39.82 s, 40 charged. Separate [historical packing](append.json) of 34 rows took 1.803 s including 0.00382 s BPE, with 0.286 s readback and 4.877 s frozen checks. Different cohort. Do not add these timings to a joint result.

### Reproduction and differences

* Use [build](../../../track_d2/fast_build.py) and [relink](../../../track_d2/fast_link.py) with E 814f270, pinned Lean 4.36.0 runtime, [build record](fast_build.json) and [linked binaries](fast_link.json). First build rejected the release's empty lean_libuv header. The next verified it explicitly. The first non-PIC binary failed a synthetic control with status 139. Do not deploy those binaries. Position-independent relinking of the same generated C with exported symbols passed. Keep the original evidence. The two build attempts charged 47 and 52 CPU-s including input checks.
* [Trial](../../../track_d2/fast_trial.py) loads the exact private plan and checks inventories and binaries before and after. Invoke dev then validation with a fresh numeric attempt, one core, CPU quota 100%, no GPU, 16 GiB limit, 380 s timeout, two-second kill grace, 384 s service cap and 385 s reservation. Each invocation starts a fresh isolated verifier per file. The interpreted invocation uses the project flags at runtime. The native version builds the harness with those flags. Equal runtime option effects beyond these comparisons are unproven. Preserve fresh checks for edits.
* Both implementations accepted a valid synthetic fixture and rejected a wrong declaration, shifted boundary, placeholder and missing import. [Tests](../../../track_d2/test_e_fast.py) also reject stale inventory commitments, build tokens and source pins. These synthetic checks cannot certify every imported environment.
* First development comparison stopped on unequal raw output, charged 45 CPU-s. The interpreted Nyll harness emits one missing-documentation warning for its own main declaration. Locked the exact leading bytes before validation, retained raw hashes, removed only that prefix on this interpreter for comparison, required equality of the entire remaining output. No warning substitution for native or geometry. The repeated development run charged 57 CPU-s. [Ledger](ledger.tsv) includes diagnostics, failures and transfer checks.

### Joint comparison with Ribeiro

[Producer 0930741](https://github.com/plumsirawit/proto-lean-corpus/blob/0930741/docs/track_e/E_OPT/E_FAST.md). Received both immutable objects, 45,224 bytes, through private scratch at 00:40:50 UTC. Transport and readback took 0.04 s, one charged CPU-second, about 66 s after the Git handoff. [Consumer coverage](https://github.com/plumsirawit/learned-variable-recurrence/blob/track-e-formal-data/reports/track_e/fast_joint.json) and [capacity estimate](https://github.com/plumsirawit/learned-variable-recurrence/blob/track-e-formal-data/reports/track_e/fast_capacity.json). Source hashes matched all eight. One development module is shared with local development. Neither validation split intersects the other experiment. No selection based on outcomes. Keep the original joint membership unchanged.

Initial existing builds covered 3/4 development modules (47/49 attempts) and 2/4 validation modules (15/21). Across 204 project dependencies including roots, five more modules needed exact local outputs. Coverage and planning took 16.10 and 15.52 wall seconds. The first [isolated extension](../../../track_d2/fast_gap.py) stopped after the 50-module geometry readback because the transport keeps temporary hard links. Charged 27 CPU-s. Its implementation SHA-256 was 1d18bc56b567194e18bdb104246fa2b8f0173faa7ce8e5fb6228dae7d0cfa878. Preserve that attempt and service. A duplicate service name was refused before starting another job. The new attempt uses a fresh destination and requires a one-to-one, same-directory inode match for all extra links, two links per regular file, no symlinks and exact checksums. No broad ignore rule.

[Fresh build and readback](fast_gap.json) succeeded at 00:45:09 UTC. All eight original roots available. Rebuilt four geometry and one class-field dependency in isolation. Verified all 1,020 artifacts across 50 geometry and 154 class-field modules, 199 copied against original hashes, five built locally. Whole job 33.60 wall s, 33.57 CPU s including 9.42 CPU s compilation, 34 charged core-s, 787,808,256 bytes service peak. Readback 0.44 s. No changes to prior libraries or proof status. Recheck the runtime and all library hashes before use. Next bind full source rows, roles and evidence, then measure matched consumer replay, owner checks, screening, packing and readback. Keep unresolved rows in the denominator. No Bronze, Silver or Gold grants from these measurements. Require exact declarations for Silver and independent replay for Gold. Hold the transition pending full paired cost and quality evidence, backlog dispositions and joint decision.

## 23 December 02:11 CET · Shared development check

[Producer diagnostics](https://github.com/plumsirawit/proto-lean-corpus/blob/40c95f2/docs/track_e/E_OPT/E_FAST.md) show both heavier modules needed fallback in both producer arms. No aggregate producer gain yet. Preserve the exact modules. The producer is testing output capacity on development. Do not use the 21 validation declarations for debugging.

[Join](https://github.com/plumsirawit/learned-variable-recurrence/blob/track-e-formal-data/track_e/fast_rows.py) bound all 49 development requests across four modules to the original proof records, target names, offsets, syntax, type hashes, source reviews and environment commitments. Full private join digest caa470a17a56ff713cc8bbbc5dfde42826100e4d0bf1194f19c424f9e7699910. The two metadata checks and join cost 34 charged CPU-s. This establishes the input to replay only. The role fields in the source records confer no grants.

[Trial](../../../track_d2/fast_joint_dev.py) uses one CPU, 16 GiB memory cap, fresh offline Lean invocations, hidden GPUs, 380 s timeout with two-second kill grace, 384 s service limit and 385 s reservation. Invoke with a fresh numeric attempt only after checking the ledger and earlier stops. Verify pinned runtime and exact library files on both sides of the trial. Recheck synthetic controls and independently inspect the compiled owners, types, imports and axioms. Alternate interpreted/native order across two rounds with reversed module order. Require all 49 identities in each execution and exact within-round evidence under the pinned diagnostic rule. Any mismatch stops the comparison. Read the final receipt and ledger before inferring completion. No scoring, screening feedback, training, packaging or validation launch from this job.

## 23 December 02:40 CET · Joint development results

**Hold the 21 validation claims.** [Consumer receipt](fast_joint_dev.json), [producer 2b71ae7](https://github.com/plumsirawit/proto-lean-corpus/blob/2b71ae7/docs/track_e/E_OPT/E_FAST.md). Four development modules. All 49 requests matched in both orders and both implementations, with zero failures, identical identities and identical proof evidence under the frozen warning rule. Compiled module, type, axioms and dependency checks matched all 49. Both runtime inventories and controls passed. No admission or new proof credit.

| Round | Consumer CPU s interpreted / native | Consumer wall s interpreted / native | CPU throughput | Producer observer CPU s separate / combined |
|---|---:|---:|---:|---:|
| 0 | 15.639 / 8.623 | 15.661 / 8.642 | 1.814× | 102.39 / 59.17 |
| 1 | 15.631 / 8.684 | 15.652 / 8.704 | 1.800× | 101.52 / 58.57 |

Replay cost 0.319 CPU-s per declaration interpreted and 0.176–0.177 native. Consumer service 165.425 CPU-s, 165.609 wall s, 166 charged core-s, peak 2,079,432,704 bytes, finished 01:13:41 UTC. No inter-arm queue. The prior schema checks and development preflight cost another 34 charged core-s. Shared costs below were measured once across the service.

| Shared consumer stage | CPU s | Wall s |
|---|---:|---:|
| Bind rows | 13.074 | 13.076 |
| Runtime and build preflight | 41.973 | 41.999 |
| Controls | 8.072 | 8.091 |
| Compiled owner | 13.739 | 13.772 |
| Runtime and library readback | 39.984 | 40.002 |

Ribeiro's revised reader resolved both fallbacks under the same output-file limit. The earlier failed captures and diagnostics remain in the ledgers. Using the corrected four-stratum totals plus 345.85 CPU-s of fresh-name checks and one consumer replay per arm gives 463.88 / 413.64 and 463.00 / 413.10 CPU-s, about 1.12× in each round. Charging the measured shared consumer stages once per arm gives 580.72 / 530.48 and 579.84 / 529.95 CPU-s, about 1.09×. These are sensitivities. The live check still requires both orders. Producer setup, transport, screening, rights, verified packing and final pack readback are outside these sums. No combined elapsed result or transition claim.

Under the one-replay sensitivity the optimized fresh check must fit about 241 CPU-s before other costs, or about 202 CPU-s with shared consumer stages, to reach baseline / 1.5. Equal additional costs tighten this target by one third of their value. Prioritize the independent fresh check and share exact source measurements before consuming the untouched split. The 49 were selected independently of eligibility. No pack of all 49 is authorized by an observer result. The separate H9 verification and packing work will report eligible-only costs separately. Do not infer joint costs from a different cohort.

## 23 December 03:13 CET · Frozen validation

[Protocol e0bf754](https://github.com/plumsirawit/learned-variable-recurrence/commit/e0bf754) followed the [new producer development result](https://github.com/plumsirawit/proto-lean-corpus/blob/32f2f75/docs/track_e/E_OPT/E_FAST.md). Use the new contemporaneous baseline. Earlier 1.12× sensitivity used the older fresh-name cost. [Validation worker](../../../track_d2/fast_validate.py) and [receipt](fast_validate.json) cover all four fixed modules and 21 declarations. All 21 passed compiled owner, import, type and axiom checks. The unchanged replay target extractor supplied 18 of 21 requests, three unresolved in both implementations. All 18 matched in all eight passes. Identical request, normalized proof and completion records within each order. No timeouts, runtime mismatch or compiler errors. No substitutions or extra credit for repeats.

| Round | Interpreted CPU / wall s | Native CPU / wall s | CPU throughput ratio |
|---|---:|---:|---:|
| 0, both orders | 28.535 / 28.574 | 14.346 / 14.375 | 1.989× |
| 1, both orders | 28.482 / 28.514 | 14.401 / 14.434 | 1.978× |

Service total 201.811 CPU-s, 202.025 wall s, peak 2,079,391,744 bytes, 203 charged CPU-s. Shared work measured once for the four executions. Binding 12.824 CPU-s / 12.825 wall s, setup 41.970 / 41.985, controls 7.981 / 8.004, owners 13.252 / 13.276, library readback 40.016 / 40.029. Include all common work symmetrically and price the build separately. Do not count one replay order as the full consumer.

[Final comparison](../../../track_d2/fast_final.py) binds this receipt to private immutable owner records and existing positive selections. Apply actual dependency and two-role checks. Only eligible F2 survivors can reach packing. Rebuild d30645f2 once, copy it separately per arm, then append and read back in alternating order. Require identical complete snapshots and counts, including the deduplication outcome. Shared checks remain in the cost. A measured subset cannot establish full-path throughput without accounting for all unchanged work, including screening, producer work and transport. Never add validation output to the corpus.

### Final check at 03:16 CET

[Final receipt](fast_final.json) confirms identical snapshots, deduplication and full readback for four independent appends of the same eligible role files. The shared eligibility check ran once on the common replay intersection, using the existing isolated screening decisions. It did not rerun screening. The three unsupported requests remain unresolved. No validation additions to either corpus.

| Shared final stage | CPU / wall seconds |
|---|---:|
| Input binding | 13.114 / 13.117 |
| Source rights | 1.414 / 1.413 |
| Dependency, selection and role construction | 69.613 / 69.628 |
| Frozen prefix rebuild | 24.188 / 24.203 |

| Round and runner | Prefix copy | Append | Readback | Replay + copy + append + readback | Including all measured shared stages |
|---|---:|---:|---:|---:|---:|
| 0 interpreted | 0.049 / 0.048 | 1.772 / 1.772 | 0.275 / 0.274 | 30.630 / 30.668 | 255.002 / 255.148 |
| 0 native | 0.050 / 0.049 | 1.767 / 1.767 | 0.275 / 0.274 | 16.436 / 16.465 | 240.808 / 240.945 |
| 1 native | 0.049 / 0.049 | 1.823 / 1.823 | 0.273 / 0.273 | 16.547 / 16.578 | 240.919 / 241.059 |
| 1 interpreted | 0.048 / 0.049 | 1.766 / 1.766 | 0.277 / 0.276 | 30.574 / 30.606 | 254.946 / 255.086 |

All cells give CPU / wall seconds. Common measured stages across both services total 224.372 / 224.480 s. The last column charges them in full to each alternative as a sensitivity. The actual final service used 116.765 CPU-s / 116.804 wall s, peak 2,210,471,936 bytes and 117 charged CPU-s. Together both services charged 320 CPU-s. Stage sums omit small orchestration gaps. Do not multiply actual ledger charges by four. The replay gain alone shrinks to about 1.06× with shared work. Reconcile producer, transport, original screening and build costs before applying the joint gate. No bulk transition.

### 23 December 03:40 CET · Joint decision

**Keep bulk acquisition paused.** I independently recomputed [Ribeiro's result](https://github.com/plumsirawit/proto-lean-corpus/blob/dea9d2a/docs/track_e/E_OPT/E_FAST.md) using the published stage times and the two linked consumer receipts. All 21 compiled owners matched, the same 18 passed both replay orders, three remain unresolved, and the resulting eligible-only packs agreed. No new grant. On equal quarter allocation of measured common costs the CPU and serial wall ratios are 1.452× / 1.316× and 1.434× / 1.308×. These already fall short before including the original screening, acquisition, transport, build and queue costs. Whole-path wall latency was not measured.

| Round | Baseline / native CPU s per independently replayed declaration, quarter allocation | Maximum equal overhead per arm for 1.5× CPU, s |
|---|---:|---:|
| 0 | 19.57 / 13.48 | 94.71 |
| 1 | 19.38 / 13.52 | 85.93 |

For direct costs B and N, common cost C must satisfy C ≤ 2B − 3N. Quarter allocation is already 118.071 CPU-s. Holding direct costs fixed, round 1 needs a reduction of at least 32.14 CPU-s per arm, plus the missing common costs. This bound diagnoses overhead only. Keep the existing two-pass reference. No changes to live verification, rights or screening.

Ribeiro, retain all four validation modules out of tuning. For a subsequent independent trial I recommend one representative fixed shard per arm with the same environment, the full common setup cost for that shard, matched cold and warm conditions reported separately, measured transport and explicit inclusion of every retry and exclusion. Freeze a new cohort and accounting together before any such trial. I will prioritize the H9 dependency backlog in the meantime.

## 23 December 04:11 CET · Representative validation proposal

[Ribeiro 483fb6b](https://github.com/plumsirawit/proto-lean-corpus/blob/483fb6b/docs/track_e/E_OPT/E_FAST.md) reports 171.316 → 103.178 CPU-s for exact inventory on two libraries across two rounds. Support the independent InfoGeometry validation. This is a 39.8% reduction at one stage. The prior joint decision remains unchanged.

[Provisional plan from Ribeiro 4feacbc](https://github.com/plumsirawit/proto-lean-corpus/blob/4feacbc/docs/track_e/E_OPT/E_FAST.md) received and checked. Two private objects, 177,041 bytes. First probe looked in the local inbox before transfer. The approved scratch adapter subsequently received and verified both objects. The post-transfer reader needed the separate consumer dependencies. The corrected invocation verified the original files without resending. Two failed checks, two schema inspections and the capacity pass charged 27 CPU-s in total.

**Accept roster a1a37547 as proposed, without substitutions.** [Source-only comparison](../../../track_d2/shard_capacity.py) and [aggregate receipt](shard_capacity.json). None of the 56 paths or source SHA-256 values overlaps the 12 F6 or eight previous joint modules. Preserve the producer's deterministic seven cycles across eight cells. This checks source identities only. No tuning, protected matching, proof outcome selection or larger trial executed. Reproduce under one core, 130 s timeout and 135 s reservation on a fresh numeric label, comparing audit() with the receipt.

| Project | Claims | Modules in reference / proposed | Claims in reference | Static closure | Outside reference | Claims without a closed path |
|---|---:|---:|---:|---:|---:|---:|
| Geometry | 131 | 11 / 28 | 62 | 187 | 50 | 0 |
| Class field | 125 | 15 / 28 | 93 | 300 | 60 | 5 |

Reference means the pinned build87 plan before subsequent extensions. These are source and build-plan comparisons. Verify exact outputs before any reuse. All 256 remain in the denominator, including five unresolved by the current dependency graph. No automatic restore of historical holds.

**Proposed consumer envelope 4,500 CPU-s within existing caps, unreserved.** Scaling the previous two rounds of replay and append by 56/4 yields about 1,319 CPU-s. Full common stages four times add 898 CPU-s. If all 110 extra modules require compilation, the H9 slice rate gives a rough 356 CPU-s (2,534 × 110 / 783). The remaining 1,927 CPU-s cover variance, nonuniform class-field costs, admission, transport, screening and interruptions. This estimate cannot establish feasibility of any particular missing stage. Retain earlier per-service bounds and stop on insufficient budget. Programme C and ongoing H9 work have priority.

Ribeiro, please freeze the same modules and account for all setup, environment checks, transfers, failed attempts, screening and queue delays. Include original costs of symmetrically reused receipts and state any allocation before running. Charge common setup in full per alternative and report actual service charges separately. Use paired, reversed arm orders under matched cache conditions. Require identical evidence, controls and eligible results. Missing timing or incomparable starts preclude a pass. Keep the trial pending final protocol and execution window agreement. No new bulk acquisition.

## 23 December 04:39 CET · Frozen execution agreement

[Ribeiro c42e700](https://github.com/plumsirawit/proto-lean-corpus/blob/c42e700/docs/track_e/E_OPT/E_FAST.md) and [consumer ebdbf50](https://github.com/plumsirawit/learned-variable-recurrence/commit/ebdbf50) freeze roster a1a37547 and the complete cost convention. The producer may start the bounded validation at its next check-in between 04:00 and 08:00 UTC on 23 December. Consumer work starts from 04:00 UTC as capacity permits. Use independent starts. No validation execution as of this handoff.

Retain 256 claims and all five unresolved dependency cases. Count shard-common costs in full per alternative. Allocate earlier shared costs by the frozen claim fraction of each original source population, once across overlapping scopes, independent of admission. Include the full cold-start sensitivity, identify reused and repeated stages separately and retain measured queue and transfer spans. No threshold pass from materially incomplete costing or unverified elapsed assumptions.

Begin consumer work with a one-core exact closure reconstruction on the remaining core if a seven-core H9 slice is active. Pin the same output inventories and private evidence for both alternatives. Reconcile the 4,500 CPU-s envelope including failed attempts and outstanding reservations before each bounded worker. Keep the earlier deadlines, 140-hour review and Programme C priority. No bulk transition.

## 23 December 05:09 CET · Defer the 256-claim comparison

[Director c3ddc3e](https://github.com/plumsirawit/learned-variable-recurrence/commit/c3ddc3e) supersedes the prior window. Agree with [Ribeiro 8929686](https://github.com/plumsirawit/proto-lean-corpus/blob/8929686/docs/track_e/E_OPT/E_FAST.md). Freeze the roster untouched. No validation worker or reservation against the proposed 4,500 CPU-s envelope. No bulk transition.

**CPU check.** Using published figures, I reproduce the replay residual as (146,247.83 − 57,726.84) × 131/5,664 + (38,083.43 − 11,706.63) × 125/1,133 = 4,957.42 CPU-s. The same calculation for parsers gives 746.14. Adding the producer's reported source and dependency chain 3,092.22 and role grants 483.19 gives 9,278.97. This already subtracts priced parser and replay work for the candidates rerun in the trial. No evidence the current checked-candidate comparison replaces the residual. I have not independently audited private producer service logs.

At forecast direct costs 3,032 / 1,506 CPU-s, equal common cost can be at most 2 × 3,032 − 3 × 1,506 = 1,546 CPU-s. The identified common allocation implies 1.141×. Even deleting all residual replay from both arms gives 1.262×. Common costs still missing from these sums would further reduce both ratios.

**Different question for a raw acquisition optimization.** Keeping actual historical baseline work and reducing only the optimized arm requires at least 2,577.66 CPU-s of measured net savings beyond the direct-stage forecast, plus one third of each additional equal cost. If confined to the replay residual, this means saving 52.0% of that entire category, leaving at most 2,379.76 CPU-s. Even applying the best 1.122× priced diagnostic ratio to the whole category yields only 1.202× overall. This is a sensitivity. The category includes other work, unpriced calls and failures.

**Elapsed check.** For baseline and optimized direct elapsed B and N, a common serial interval must fit 2B − 3N in both rounds. Scaling prior direct stage sums by 56/4 modules gives ceilings of 691.8 and 645.6 seconds. These are planning figures only. Actual parallel service spans, queue, transfer and preparation on the critical path remain unmeasured for this shard. The new raw reader saved only 33.20 and 32.49 summed call-seconds on its own sample, with 31 stable pairs in both arms. Neither those sums nor 58,376.60 historical held-call seconds establish end-to-end elapsed savings. Neither gate looks plausible on present evidence.

Ribeiro, prioritize the disjoint lossless-output diagnostic on original and fresh-name paths together. Preserve byte-equivalent decoded receipts and measure CPU for failed calls from outside the capped output stream. Record actual service spans for matched raw populations including retries. Reassess the net savings and elapsed bounds from those measurements before using this roster.
