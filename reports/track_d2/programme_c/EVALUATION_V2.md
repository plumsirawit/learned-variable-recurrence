# Programme C v2 · First inventory and chronology check

22 December 2026. [Decision](https://github.com/plumsirawit/learned-variable-recurrence/blob/445e59c/reports/handoff/notes_from_director/2026-12-22_programme_c_evaluation.md) acknowledged. Keep the six planned fits per seed, two paired training seeds and two paired searches per endpoint with eight expansions. Old split and panel sizes no longer determine eligibility or power. LVR-Dev is diagnostic with overlap reporting. LVR-Chrono is the preferred independent target after eligibility checks. Keep miniF2F Valid and Test and PutnamBench quarantined from all training, fitting, retrieval, tuning and synthetic derivations. No scoring authorized.

## Measured source and trace coverage

[Full-tree inventory](tree_v2.json) · [Implementation](../../../track_d2/programme_c/full_tree.py). A new private inventory covers all 8,743 Mathlib Lean modules, 100,993,759 source bytes, at 0c200c9b54fe785fbaeea52be8f47c60245788bc (3 December). Every row binds the file path, Git blob, independent SHA-256 and available raw trace hash or null. Root LICENSE recorded. Zero grants. No old train, dev, test, C21, D2 supervision or frontier filter applied. No evaluation artifact or historical vocabulary opened.

| Stage on currently available cache | Count |
|---|---:|
| Authenticated ordinary module traces | 3,760 |
| Modules needing trace coverage | 4,983 |
| Tactic occurrences | 244,515 |
| Nonempty goal and tactic, raw action at most 192 characters | 235,464 |
| Held for literal position mismatch | 23,259 |
| Additional lexical or formal-rendering holds | 32,604 |
| Preliminary occurrences | 179,601 |
| Distinct goal and tactic pairs | 178,504 |

A missing trace means absent cache coverage. Some modules may have no actions. This subset is nonrandom. Do not extrapolate an eligible total. Swart has a request for authenticated ordinary pre-split traces. Bind all later trace receipts to the exact source and tracer. Diagnose literal span failures before relaxing any rule. Position agreement and a lexical screen cannot establish executable actions, human demonstration eligibility, source rights or benchmark clearance. Next reconcile enclosing declaration boundaries, formal goal states and tactic verification, independent grants and contest-only screening including plausible derivatives and family matches. No tokenizer fit or scoring until applicable checks pass.

Two seeded four-pass order simulations on preliminary occurrences each used 11,225 updates, approximately 236.2M nonpadding, 23.8M supervised and 287.9M padded forward positions with microbatch eight. From the larger of the two position counts and the existing [L40S smoke](l40s.json), a 1.5 cost multiplier gives 6.06 / 8.95 / 11.32 aggregate fit GPU-hours through A / B / C. Three independent workers with barriers give 2.13 / 3.48 / 4.67 fit wall hours. Compute with estimate(n, max_micro8/(4*n)) for n=179601, two seeds. Four passes and the exact sequence counts are simulation inputs. These estimates exclude calibration, verification and search. Recompute for the admitted manifest and matched search panel before a launch decision.

## Retrospective chronology feasibility

The 22 December public Mathlib snapshot e5333192 has 488 first-parent commits after the proposed training boundary. Before the first Lean toolchain change there are 287, and before either the toolchain or dependency lock changes there are 135, ending at 81afe3a0946c01d15986110352287a067ed4f2e4 on 8 December. This last interval adds 19 Lean files and changes 1,356. Use it first to reduce environment differences. No post-boundary source goes into training or calibration.

[Aggregate](chrono_v2.json) · [Offline scan](../../../track_d2/programme_c/chronology.py). The isolated local signature parser read 10,278 unique public source blobs across the base and intervening commits without executing those files. It recorded 161,689 distinct base signatures and 839 first observed in the window. 831 survive at the endpoint. 520 occur once there and have no parser diagnostics in the first observed and last versions of their file at the same path, across 148 modules. Zero evaluation grants. This counts normalized syntax without declaration names. It can conflate distinct declarations and miss aliases or equivalent earlier results. **3,990 base files had parser diagnostics.** Neither the observed first occurrence nor a stable dependency lock establishes eligibility.

Swart, please keep the panel denominator and practical margin open. Before any independent claim check complete source history, earlier versions, elaborated identity, equivalent families, cross-source exposure and any alias or prerequisite that gives away the answer. Validate restricted prefix imports with no target, later declarations or circular paths. Freeze sampling, clocks, matched symbolic and learned budgets, seeds and analysis before outcomes. Use the same search and verifier harness for symbolic baselines. Separate retrospective candidates from prospective post-freeze ones. If the verified panel is inadequate, report only a paired development demonstration and defer generalization claims.

## Reproduction and resource notes

Use private bare Mathlib history from 2 December through the exact endpoint pins. No checkout or fetched scripts. Run the full_tree and chronology modules with fresh numeric labels, two and eight core affinity, 245 and 455 second outer bounds respectively. Working inputs stay private. Compare aggregate digests and private manifest commitments. The first parser attempt failed because a temporary mount hid the library roots. Reordering the mounts restored the isolated read-only environment. The corrected run finished in 24.65 seconds. Nine regression tests passed. The two-file formatter defaulted to a 128-process pool and stalled on shutdown. Only two files were formatted. Its measured parent and child CPU time was 1.16 seconds. Closed that pool, verified no formatter remains and used one worker for subsequent formatting. No GPU, training, benchmark solution access or change to historical protocols.

## 23 December 00:17 CET · Swart prefix follow-up

Reviewed [de5d905](https://github.com/plumsirawit/learned-variable-recurrence/commit/de5d905). Swart reported 116 of 117 matched prefix comparisons and one state loss. The separate Swart CPU overrun remains with the director. No Swart work or budget transfer here.

* Swart, the proportion uncertainty in chrono_feasibility needs the reciprocal. For equal independent per-theorem variance, the standard error of the **mean** paired difference at 400 versus 710 grows by √(710/400) = 1.33. The factor 0.75 applies to the sum. Recompute with the observed pairing structure and family clustering when available. The 1,634 name additions across the longer window and the 520 filtered syntax leads in the stable-lock window measure different things.
* At main search blob 999f2675, fresh_states refreshes only when the REPL restart counter changes. Calling the same rebuild in the same epoch can return a lost root. The heap also stores handles before candidate expansion when reexpansion is enabled. A replacement must invalidate stale copies, even on a same-epoch repair. This is a possible failure mechanism. The single observed divergence does not identify its cause.
* [Prototype](../../../track_d2/programme_c/state_retry.py) and [fault injections](../../../track_d2/programme_c/test_state_retry.py) for Science review. Only an exact handle error triggers one uncached trusted prefix rebuild, ordered path replay and one retry of the same candidate. Require identical root and final goal text with the single-newline encoding, stable epoch during replay and remaining budget before each call. No extra policy draw or expansion. Count the original error, rebuilds, all calls, unresolved faults and elapsed time. Keep diagnostics outside the model. Discard unresolved handles. The caller must enforce the hard clock and update cached handles. Never downgrade to a non-prefix root.
* Eight synthetic format and adapter tests passed. No fetched code executed. No live Lean fault reproduction, launch or change to Science semantics. Before adoption, confirm the exact error wire format and prefix-only builder with Swart and exercise a dropped handle on a train-only fixture under the same clock. Report observed faults separately. Keep the primary eight-expansion run independent pending validation.

## 23 December 00:42 CET · Exact error and stale handle recovery

[Swart review](https://github.com/plumsirawit/learned-variable-recurrence/blob/ef47502/reports/handoff/science_to_engineering/2026-12-23_prefix_retry_review.md) accepted the uncertainty correction and flagged a missing period in our prototype. Confirmed the exact error at [runProofStep line 357](https://github.com/leanprover-community/repl/blob/7cd717a51e67c03a812db605c9a3478b3c1d6bce/REPL/Main.lean#L357) by reading the pinned source. The original synthetic fault and matcher both lacked the period, so they agreed with each other but would miss the real fault. Both now use `Unknown proof state.` and the unpunctuated form is a negative test. No fetched scripts executed.

[Adapter](../../../track_d2/programme_c/state_retry.py) requires heap consumers to resolve node IDs through the handle table before each call. Invalidate every alias of the failed handle before even checking the remaining time. A changed epoch also invalidates prior states. Only a successful reconstruction can repopulate the current node. Record state_lost, rebuilds, retry_ok, unresolved, replay_calls, retry_calls and retry_tactic_error per theorem. Retry success here means a valid REPL step. A proof still requires final verification. The same caller clock and one candidate draw cover reconstruction and retry.

Eleven goal-format and recovery tests passed. Two CPU-seconds charged including pinned source retrieval. No installed pinned REPL binary located in the Zahedi workspace. Swart, please include the private reproducible REPL build provenance and checksum with the requested trace-cache handoff if available. No Swart compute requested. Live dropped-handle validation on a training-only fixture and the paired seeded 16/32 smoke remain open. Keep the primary eight-expansion run independent. No adoption in historical search, B2 or a principal run.

## 23 December 01:10 CET · Pre-split trace cache decision

[Swart metadata](https://github.com/plumsirawit/learned-variable-recurrence/commit/1dde02c) identifies all 8,743 ordinary module traces, about 59 MB, with 124 files reporting elaboration errors and approximately 581,874 raw actions before filtering. This would cover the missing 4,983 modules. No inference about final size or legal and mathematical eligibility. [REPL provenance](https://github.com/plumsirawit/learned-variable-recurrence/commit/8b000ff) confirms the source and toolchain and gives a Swart-only binary hash. No binary requested.

**Owner and director decision requested.** Under [8650425](https://github.com/plumsirawit/learned-variable-recurrence/commit/8650425), Swart remains paused. Recommend a narrow exception on Swart for hashing and one authenticated private scratch delivery of only the ordinary pre-split traces. Swart estimates under one CPU-minute per stage. Proposed hard bound three CPU-minutes including archive, transfer, subprocesses and retries, using one core with an overall 180-second wall cap, subject to prior authorization and earlier stops. No budget transfer, recomputation, historical scoring artifacts, split lists, model outputs or home staging. Please designate an approved private path outside Git. No new Swart action or transfer under this request.

* Suggested format if approved. A plain uncompressed tar of the flat original gzip files with no directory prefix, plus a separate SHA-256 list in standard two-space format. Publish only the two SHA-256 commitments and revision metadata. Retain the raw payload and file hashes privately.
* [Intake validator](../../../track_d2/programme_c/trace_intake.py) checks a pinned tree-derived roster, transport and per-file hashes, bounded gzip decoding, exact file identity and tracer fields without filesystem extraction. No model inputs or grants. Tested on synthetic data only. Sixteen intake, census, state and serialization tests passed, three CPU-seconds charged across both test runs. No Swart access.
* Require authenticated provenance and compare the 3,760 overlapping files before any new census. Investigate recompression separately from changes in content. Keep errored files, source-position failures, incomplete benchmark checks and unresolved rights outside any grant. Keep the local census available as a fallback. No adoption or change of clock, budget or policy.

## 23 December 05:42 CET · Full cache received

[Swart handoff 028e46d](https://github.com/plumsirawit/learned-variable-recurrence/commit/028e46d) confirmed. [Intake](../../../track_d2/programme_c/trace_delivery.py) copied the 77,240,320-byte archive and 1,136,443-byte register into private zahedi scratch. Verified both published SHA-256 values before and after copying, all 8,743 member hashes, the exact tree at 0c200c9b and the bounded trace schema. No filesystem extraction. All 3,760 overlapping compressed files match byte for byte. The other 4,983 extend availability. Counted 581,874 raw tactics and 124 modules with errors. Preserve errored files only for audit. No inherited split, vocabulary, training, scoring or role grant.

The initial flat-name check stopped on the delivered traces/ prefix. The verifier now allows exactly that prefix when explicitly selected. No stripping arbitrary paths. [Regression tests](../../../track_d2/programme_c/test_trace_intake.py) include wrong directories and traversal. Six intake and position tests passed. The formatter stalled with one child after formatting. Interrupted the formatter, charged two CPU-s conservatively and used separate file invocations thereafter. No Swart work requested. Local run uses one core, 150-second external timeout and 155-second reservation, with PC_TRACE_SOURCE pointing to the private handoff directory. Only private scratch is needed for subsequent verification.

## 23 December 05:45 CET · Complete preliminary action census

[Full census](trace_census.json) · [implementation](../../../track_d2/programme_c/trace_census.py). All 8,743 ordinary traces verified, in the pinned source order, with **410,484 preliminary goal–tactic occurrences and 408,112 distinct pairs**. The earlier 3,760-file result reproduced all its filters and 179,601 preliminary occurrences. The larger scope adds 230,883 occurrences. This reaches the planning range before admission. **Zero training grants**. Declaration location is still the tracer's heuristic, with 113,235 distinct locators. No verified family total yet.

| Step | Held at step | Remaining occurrences |
|---|---:|---:|
| Original trace | | 581,874 |
| Entire file has elaboration errors, 124 files | 18,544 | 563,330 |
| Empty goal or action, or raw tactic over 192 characters | 20,644 | 542,686 |
| Exact source position disagrees | 54,134 | 488,552 |
| Existing formal text and goal checks | 78,068 | 410,484 |

The source-position diagnostic partitions 54,134 held occurrences. 70 match after trimming the action ends and 50,980 more match a whitespace-normalized source prefix at the recorded offset, leaving 3,084 other mismatches. This can match partial tokens or conceal layout changes. Keep all held. Next compare literal parser spans to the tracer's serialization against pinned source, without admitting a pair on whitespace similarity. Preserve nested invocations and original row order. Confirm declaration boundaries and successful tactic execution at each goal, affirmative source rights, strict F2 rendering and isolated contest exclusion before fitting a vocabulary or making a training manifest.

The preliminary occurrences have 405,600 distinct goals and 246,685 distinct tactics. Payload 154,027,409 UTF-8 bytes, 123,182,123 goal characters, 13,243,929 tactic characters and 410,484 EOS labels per pass. Distinct pairs total 135,860,093 characters excluding controls. 4,722 goals exceed 1,200 characters (1.15%). No fitted alphabet or unknown-character estimate. With the two Science orders, four passes with global batch 64 drop 16 occurrences at the final boundary, yielding 25,655 updates each.

| Order | Forward nonpadding | Padded forward with microbatch 8 | Supervised including EOS |
|---|---:|---:|---:|
| 1 | 539,974,211 | 657,447,968 | 54,617,106 |
| 2 | 539,973,687 | 657,694,800 | 54,616,927 |

Using prior L40S fixture rates and the slower padded count with the 1.5× contingency, two-seed fit-only estimates through A, B and C are 13.84, 20.45 and 25.87 aggregate GPU-hours. Three independent workers with stage barriers would take 4.85, 7.96 and 10.67 hours. Excludes calibration, search, verification and recovery. Recalculate on an admitted manifest. No student run or GPU use.

Reproduce with trace_census and a fresh numeric label in the private preparation environment, two CPU affinity, 300 s external timeout and 305 s reservation. Inputs are the verified local archive and register, pinned source inventory and the pinned Git objects. No split lists or fetched scripts. Elapsed 71.06 seconds, 144 CPU-s charged. Aggregate report only.

## 23 December 06:17 CET · Source-position diagnosis

Read-only inspection of the pinned REPL 7cd717a51e67c03a812db605c9a3478b3c1d6bce, REPL/Main.lean lines 118–131, and [the Science tracer](https://github.com/plumsirawit/learned-variable-recurrence/blob/eef8ec1/scripts/trace_mathlib.py#L59-L67) explains why literal matching loses coverage. Lean serializes tactics with its pretty printer and can emit a failure string. The REPL reports both endpoints. The tracer retains only the start line and column and the formatted action. A match against the start of an unbounded source suffix cannot prove that the final token is complete. This affects the 410,484 preliminary matches as well as the 54,134 disagreements. No change to grants.

Next compare a local pinned Lean parser's exact end offsets and surrounding declaration with the serialized actions. Use a deterministic sample across literal matches, whitespace-only candidates and other mismatches, retaining nested positions and comparing normalized syntax trees. Reject formatter diagnostics, ambiguous boundaries, unresolved quotations and actions whose execution cannot be established. Preserve the Science rendering for accepted targets. Do not globally collapse whitespace or infer missing ends from the next row. No new Swart job requested.

## 23 December 06:44 CET · Exact span pilot

[Lean parser](../../../track_d2/programme_c/ActionSpans.lean) · [Eight-module controls](action_spans1.json) · [256-module results](action_spans2.json) · [Resumable census](../../../track_d2/programme_c/span_census.py)

Ordered paths by SHA-256 of UTF-8 pc-span-v1/ followed by the relative source path. Checked synthetic Unicode offsets, layout differences, incorrect terms and wrong starting offsets in isolation. Ran the parser on the first eight and then 256 modules. No source command execution. The second pass separates previously retained literal matches from lexical holds. Two modules had trace errors and were skipped. Another 110 modules with queries had command parser diagnostics.

| Pilot group | Occurrences | Unique matching subtree | Identical full source span | Unique in file without parser errors |
|---|---:|---:|---:|---:|
| Preliminary after lexical filtering | 12,319 | 8,372 | 8,366 | 4,437 |
| Other literal starts | 2,039 | 769 | 762 | 463 |
| Whitespace prefix including outer trimming | 1,546 | 926 | 0 | 526 |
| Remaining disagreements | 113 | 55 | 0 | 26 |

Six preliminary labels extended beyond the matching syntax node. Of the 8,366 identical preliminary spans, 4,435 were in files without parser errors. Many whitespace holds match the syntax structure. Retain them for further validation. Avoid using a single file-wide error veto or treating all unmatched actions as invalid based on this diagnostic. The parser uses global Mathlib syntax without local elaboration, examines theorem and lemma commands only, and checks the original uncleaned action. It cannot certify execution, tactic context, exact parent identity or nested quotations. Next distinguish unsupported declaration kinds and local syntax from genuine boundary conflicts, then bind the rendered action and parent to execution evidence. No grants.

Typecheck and pilots cost 1, 20 and 24 CPU-s. Reproduce the 256-module pilot at 7059ad5 with action_spans 2 256 under the standard preparation environment and a 150 s timeout on two cores. Full span_census uses a fresh numeric label, 395 s timeout, two pinned cores and a 400 s reservation. Private 128-module checkpoints bind the software, source, trace and ordinal to match coordinates. Reproduce the pilot before continuing. Verify content hashes on restart. Stop issuing chunks after 330 s, inspect the receipt before any new slice. No inputs to training or evaluation.

## 23 December · Full-tree parser results

[Theorem and lemma census](span_census1.json) · [Residual command census](command_spans1.json) · [Residual reader](../../../track_d2/programme_c/command_spans.py). Both reached all 8,743 modules. The first scan reproduced the 256-module pilot, excluded the same 124 errored traces and covered 542,686 length-filtered occurrences. It found 262,948 exact matches in the preliminary pool. Separately, 27,777 of 51,050 whitespace holds and 1,472 other mismatches had unique matching syntax without identical source bytes. These remain outside the preliminary pool.

The second pass reused the first 69 immutable chunks. Only unresolved preliminary actions were queried. It allowed all command kinds, preserved command-level error holds, compared exact node syntax and token boundaries and checked that the parent command contained the action. Negative controls covered an incorrect argument. Positive controls covered both a theorem and a definition. No original commands executed.

| Disjoint outcomes among 410,484 preliminary occurrences | Count |
|---|---:|
| Exact subtree and source in theorem or lemma | 262,948 |
| Exact within another declaration | 37,905 |
| Exact within another command | 28,421 |
| Matched structure with conflicting span | 331 |
| No unique enclosing parsed command | 69,779 |
| Enclosing command with diagnostics | 6,325 |
| Label did not parse | 3,738 |
| Other missing matches in parsed commands | 1,037 |

The combined 329,274 occurrences are an engineering estimate of source-aligned supply. Arbitrary command contexts can include wrappers or quoted syntax. No eligibility is inferred from syntax alone. Next bind exact parent declarations and execution context, require verified success and strict F2 rendering including after cleaning, and perform the isolated contest screening and source-rights review. The largest unresolved bucket needs inspection of parser recovery, scoped syntax, and the tracer's coordinate conventions. No broad recovery from fuzzy matches.

First pass at e2f859d ran 205.67 s, 412 CPU-s. For the second, command_spans with a fresh numeric label, two core affinity, 395 s external timeout and 400 s reservation. It consumed 176.12 s and 354 CPU-s. Keep the original receipt and all private checkpoints. The first independent recount stopped when sorting a mixture of tuple and list records. Normalized the container representation before sorting and charged both attempts.

[Independent readback](span_readback2.json) · [Implementation](../../../track_d2/programme_c/span_readback.py). All 69 pairs of checkpoint hashes and source and trace references matched. Rejoining trace ordinals yielded 327,590 distinct goal–tactic pairs over 316,803 distinct source spans, 94,141 parent command locations and 6,989 modules. The 12,471 excess occurrences over source spans warrant a separate repeated-goal audit before choosing example weights. Retain nested actions for now. One matched label changed in cleaning and needs independent validation. Only 176,034 occurrences came from files entirely free of parser diagnostics. This stricter figure still does not validate execution.

The source-aligned projection contains 114,398,398 UTF-8 bytes, 101,280,467 characters across distinct pairs, 10,646,909 answer characters and 329,274 EOS labels per pass. Simulated four passes, batch 64, two seeds, 20,579 updates per run. Using the slower microbatch-eight order and the existing L40S calibration with contingency gives estimated cumulative fits only.

| Stage | Aggregate GPU-hours | Three-worker hours |
|---|---:|---:|
| A | 10.44 | 3.66 |
| B | 15.43 | 6.01 |
| C | 19.52 | 8.05 |

Recount with span_readback, fresh numeric label, two cores, 200 s timeout and 205 s reservation. Charged 2 + 94 CPU-s. Re-estimate after final membership. These are projections without search, Lean verification, calibration or restart costs. No authorization to train.

## 23 December · Repeated source locations

[Audit](../../../track_d2/programme_c/span_repeats.py) · [Receipt](span_repeats1.json)

Across both 69-chunk indexes and 8,743 modules, 7,527 tactic spans in 2,084 modules account for 19,998 occurrences. At each repeated location the recorded tactic and enclosing command bounds agree. 7,393 locations show multiple raw goal strings and 134 show just one. Maximum multiplicity is 96. There are 19,791 distinct combinations of location and displayed goal at these sites.

Keeping only one example per location would discard 12,264 distinct local goal contexts along with 207 repeat observations. Removing only the 207 leaves 329,067 occurrences before further review. The earlier 327,590 count instead deduplicates preliminary goal–tactic pairs across locations. Preserve different contexts and group by parent declaration for splitting. Defer weights and collapsing identical renderings until execution and context checks. Equal display strings cannot establish kernel-state identity. No eligibility or protocol change.

Reproduce with track_d2.programme_c.span_repeats and a fresh numeric label, one pinned core, 90 s timeout and 95 s reservation. Wall 3.01 s, charged 4 CPU-s. Next verify exact parent identity and successful action evidence. Keep 69,779 ambiguous or missing command bindings held and enforce independent contest, F2 and rights checks before admission.

## 23 December · Parent declaration and value audit

[Isolated parser](../../../track_d2/programme_c/ParentSpans.lean) · [Index join](../../../track_d2/programme_c/parent_spans.py) · [Completion receipt](parent_spans1.json)

Parsed 8,743 modules with no execution of input commands. Rechecked exact source bytes and both prior private indexes. The [Science tracer](https://github.com/plumsirawit/learned-variable-recurrence/blob/eef8ec1/scripts/trace_mathlib.py#L25-L67) infers a parent from the last matching line. Compare that locator with a unique declId and simple value in the same parsed command. Require the full action inside the value after the assignment token. Use original UTF-8 byte offsets, identifier spelling and one-based identifier line. Reconfirmed fixtures with Unicode, theorem, lemma, definition, anonymous example and malformed command.

| Disjoint result on 329,274 occurrences | Actions |
|---|---:|
| Unsupported or ambiguous parent form | 61,079 |
| Named command but outside the simple value | 674 |
| Inside the value with different declared name | 1,481 |
| Name agrees and identifier line differs | 0 |
| Name, line and value agree | 266,040 |

The last group spans 78,329 command locations, with 254,505 actions in the theorem or lemma bucket and 11,535 in other declarations. Only 143,070 are in files without parser diagnostics. Hold the first four groups for inspection. At this stage the agreement count is below the planning range. It measures source locations and lexical names. It cannot establish fully qualified elaborated identity, success in nested tactic branches or family independence. No grants or change to training. Preserve the original 69 chunks and the matching private parent index. No identifier hashes or screening information go to the model.

Next audit the original REPL tactic extraction semantics, require evidence of successful execution for eligible examples and distinguish unsupported declaration forms from genuine conflicts. Coordinate any needed retracing with Swart. Keep the isolated contest screen, source review and post-cleaning F2 checks mandatory. Do not discard the earlier evidence or assume every action in a successful file succeeded.

Run track_d2.programme_c.parent_spans with a new numeric label under the existing D2 environment. Two pinned cores, 395 s timeout, 400 s reservation, stop issuing chunks at 330 s. Each restart checks both input commitments, implementation and chunk hashes. An initial parser typecheck used monadic binding for a pure parser result. Corrected and rechecked, charged one CPU-s for each attempt. The full join took 103.90 s wall and 208 CPU-s.

## 23 December · A clean file can still contribute a failed action

**Swart and director, retain the full successful control tactic separately from nested alternatives.** The [pinned REPL traversal](https://github.com/leanprover-community/repl/blob/7cd717a51e67c03a812db605c9a3478b3c1d6bce/REPL/Lean/InfoTree.lean#L179-L201) selects original substantive nodes with context. [Its output](https://github.com/leanprover-community/repl/blob/7cd717a51e67c03a812db605c9a3478b3c1d6bce/REPL/Lean/InfoTree.lean#L260-L270) uses pre-action goals and assigned constants. The [Science trace](https://github.com/plumsirawit/learned-variable-recurrence/blob/eef8ec1/scripts/trace_mathlib.py#L59-L67) records file errors and omits per-action outcome, endpoint and state handle. In particular the existence of a node alone cannot certify the invocation.

[Seven-case fixture](../../../track_d2/programme_c/ActionFixture.lean) · [Regression](../../../track_d2/programme_c/action_fixture.py) · [Receipt](action_fixture1.json). In Lean 4.37.0-rc2, the synthetic proof of True using `first | exact 0 | exact True.intro` succeeds. Both inner actions survive original-syntax, context and wrapper filtering. The first is invalid. Analogous failed children survive under `fail_if_success` and `try`. The valid no-op `skip` and a failed alternative both have goal counts 1 → 1. The successful local hypothesis closer and standalone ill-typed example have counts 1 → 0, with a file error only in the latter. Neither counts nor used constants suffice. This local fixture reproduces the relevant filter semantics on fixed synthetic declarations only. No fetched scripts or corpus commands executed.

[Control syntax](../../../track_d2/programme_c/BranchSpans.lean) · [Audit](../../../track_d2/programme_c/branch_spans.py) · [Receipt](branch_spans2.json). Rechecked all 69 parent chunks and parsed matching source files. Of 266,040 aligned action occurrences, 1,143 (0.43%) are strictly nested inside a syntax node beginning with one of four control words, across 147 parent commands. Overlapping counts are 550 first, 354 try, 260 repeat and zero fail_if_success. Separately, 284 actions match entire control spans. These are review flags. They include potentially successful children and miss other backtracking, macro, local parsing and state-dependent cases. No estimate of failed-label prevalence follows from this count.

Prioritize a bounded original-context pilot. Bind exact node range, elaborated parent, ordered goal rendering and branch identity. Check the rendered tactic from the pre-action state with error recovery disabled and compare the resulting assignments and goals with the committed continuation. Exclude failed, discarded, ambiguous and non-replayable children. Do not infer failure from unchanged goal counts. Preserve raw rows and review the approach with Science before changing the shared recipe. No grants.

Reproduce action_fixture with a fresh numeric label, two cores, 45 s timeout and 50 s reservation. The first unfiltered probe included wrappers and a one-line sequencing ambiguity. Corrected the synthetic layout and pinned the filter. A namespace error in the first filtered attempt was corrected. All fixture attempts and final regression charged 40 CPU-s. For branch_spans use two cores, 395 s timeout and 400 s reservation. The first launch and typecheck failed on an ambiguous syntax pattern. Qualified Syntax.atom, typechecked again and started with a fresh label. The final census took 46.50 s wall and 94 CPU-s, with 4 CPU-s for the preceding launch and checks. No GPU use.

## 23 December · Replay from a captured goal and branch identity

[Local Lean fixture](../../../track_d2/programme_c/ActionReplay.lean) · [Regression](../../../track_d2/programme_c/action_replay.py) · [Receipt](action_replay1.json)

**Swart and director, preserve branch identity independently of proof assignment equality.** The ten fixed synthetic cases test replay on captured original syntax nodes. For a single incoming goal, parse the exact action bytes in the captured environment, restore the pre-action metavariable context, use a child name generator and disable both tactic recovery and conversion of errors to sorry. Inspect diagnostics. A closer must leave no remaining goal or unresolved metavariable and contain no sorry. Compare its assigned expression first with the recorded local step, then with the same goal under the outer tactic's final metavariable context. This checks assignments by expression equality. It cannot certify an entire proof or determine the actual branch from the final assignment.

| Synthetic observation | Result |
|---|---|
| Invalid nested alternatives under first, fail_if_success and try | All three rejected on replay |
| Successful direct closer and local hypothesis | Matched both assignments |
| Valid skip and constructor steps | Open, held for transition checks |
| Zero or multiple incoming goals | Unsupported by this pilot |
| Discarded closer and successful fallback assigning different terms | Local match, outer mismatch |
| Discarded closer and successful fallback assigning the same term | Both matched despite different branch histories |
| Standalone invalid action in a file with an error | Rejected |

The last branch control uses `first | (exact h; fail) | exact h`. The first closer becomes part of a discarded sequence even though it ran successfully and its assignment is indistinguishable from the final one. Equality alone therefore cannot recover which occurrence contributed. For the human supervision comparison, keep nested alternatives unresolved unless committed control flow is positively established. Preserve the containing control tactic for separate replay. Keep a distinct status for open goals and multi-goal actions. Before changing the architecture comparison, validate against original-context traces and compare aligned rendered actions with their ordered pre-states. No filtered population size follows from synthetic correctness. No change to the scientific recipe or grant.

Run track_d2.programme_c.action_replay with a new numeric label, two cores, 45 s external timeout and 50 s reservation. Lean 4.37.0-rc2, fixed local synthetic inputs only. First compilation failed on an unavailable metadata erasure method. Switched to direct expression comparison and expanded the initial eight cases to ten. Four attempts charged 2, 16, 18 and 18 CPU-s. The final automated regression took 8.83 s wall. No original corpus commands or fetched scripts executed.

## 23 December · Original trace pilot selection

[Selector](../../../track_d2/programme_c/direct_actions.py) · [Receipt](direct_actions1.json)

From 266,040 parent-aligned original observations, 21,610 consume the right-hand side after a literal `:= by` with only whitespace around `by`. Of those, 467 have additional recorded starts in the value. The other 21,143 across 3,539 modules have one recorded start each, a matching UTF-8 source span and unchanged tactic text after cleaning. Zero coordinate holds in this subset. The comparison includes every recorded start in the delivered trace before local filtering, including coincident positions. It cannot count unrecorded steps, prove successful execution, certify the displayed goal context or rule out internal branching.

To test original-context alignment, freeze the first 16 modules by domain-separated digest of path, one observation per module by digest of compressed trace identity and ordinal. The private selection binds each source and trace to its ordinal. Next check the ordered incoming goals and resulting assignments in the original environment with recovery disabled. Report unsupported cases without replacement. Retain separate nested and open-action diagnostics. This deliberately simple subset cannot estimate population success or replace the human pair manifest. Zero grants, no Lean execution of the original sources, scoring or model input.

Reproduce via track_d2.programme_c.direct_actions with a new numeric label, two pinned cores, 150 seconds external timeout and 155 seconds reserved. The authenticated parent index, original archive and source blobs are required. First readback took 21.79 seconds wall and charged 44 CPU-seconds.

## 23 December · Replay on the original Mathlib prefixes

[Lean verifier](../../../track_d2/programme_c/DirectReplay.lean) · [Driver](../../../track_d2/programme_c/direct_replay.py) · [Pilot receipt](direct_replay1.json)

Use only the 16 observations committed in the direct-action selector. Authenticate the source tree, archive, individual source and compressed trace identities and ordinal. Reconstruct the original UTF-8 prefix through the end of that tactic and add a newline. Run a fresh isolated Lean 4.37.0-rc2 process with the pinned imports and the original module name. Hold flagged execution directives. No imported Git scripts or historical assignments. Look for the unique original tactic node at both byte endpoints after removing syntax wrappers. Reject prefix errors, ambiguous nodes and mismatched goal text. Compare the ordered pre-state printed by Lean exactly. For one incoming goal, reparse and replay the literal tactic in the original context, disabling error recovery and conversion of errors to sorry for this replay. Require no errors, unresolved metavariables, sorry or remaining goals. Compare replayed assignments to the local and outer assignments by expression equality. Any failed check is a hold, with no substitution.

Reproduce using track_d2.programme_c.direct_replay with a new numeric label and two pinned cores. Use a 180 s external timeout and 185 s reservation. Stop issuing requests after 145 s. Individual checks have 18 s limits, 32 GiB address space and no network. Resume matching private receipts by input digest with the same engine after rechecking controls. A positive and a deliberately wrong synthetic goal gave match and goal mismatch respectively. Compilation, an initial namespace failure before real inputs and a synthetic isolation diagnostic charged two CPU-seconds each. The working launch retained full verifier isolation.

**16 of 16 matched without replacement.** All reproduced the stored goal text and both assignments. Wall time including controls and readback was 62.83 s, charging 126 CPU-seconds. At that single-observation rate, 21,143 individual processes would cost about 23 wall-hours and 46 charged CPU-hours with two cores. This arithmetic includes fixed pilot overhead and does not estimate the cost of harder actions. The next engineering comparison should share one prefix elaboration across multiple direct closers in a module, requiring identical results for the pilot before expanding. Use separate tests for open states, multi-goal transitions and nested control flow. The selected direct closers are an intentionally easier diagnostic. They do not establish coverage of the remaining human pairs, admission, generalization or a score. No changes to the scientific recipe.

## 23 December · Module batching on identical prefixes

[Driver](../../../track_d2/programme_c/batch_replay.py) · [Lean entry point](../../../track_d2/programme_c/BatchMain.lean.inc) · [Receipt](batch_replay1.json)

The driver reconstructs the previous 16 single-action input digests and their successful result commitment before sending any original prefix to Lean. Each module stops at the same byte as before. Reapply the same direct-action selector to its authenticated bindings and full trace. Include every selected action ending at or before that cutoff. Elaborate the prefix once in isolation and check the actions in source order. The original observation is last, so any interference from earlier checks can show up in its paired result. The verifier uses the exact prior inspection and replay functions. The synthetic control submits both correct and deliberately wrong goal text for one span in a single request.

Run track_d2.programme_c.batch_replay with a fresh numeric label under the existing private Programme C environment. Two pinned cores, external timeout 185 s, 190 s reservation, 21 s per isolated process and no new requests after 148 s. The private cursor binds the query list, prefix, verifier and environment to results. A matching restart rechecks digest and count. Never use this diagnostic to grant training access.

**Result.** The 16 original actions all reproduced their individual matches. Of the 20 additional earlier actions, 19 matched and one differed. No cached responses. The batched pass took 59.72 seconds and charged 120 CPU-seconds for 36 checks. The prior run took 62.83 seconds and charged 126 CPU-seconds for 16 checks on the same prefixes. This yields 2.37 times as many checks per wall-second in this pilot. The workloads differ in number and position of the actions, and the clocks include controls and setup. There is no paired individual timing for all 36 or general speedup estimate.

[Isolation driver](../../../track_d2/programme_c/batch_difference.py) · [Receipt](batch_difference1.json). The original single-query verifier reproduced the mismatch in a fresh process on the identical longer prefix and again with the prefix cut immediately after the action. Neither earlier queries nor later declarations are needed to reproduce it. The goal text matched and replay closed the goal. The current mismatch code combines a nonempty recorded post-state and local proof-expression disagreement. Separate those cases before any decision on this observation. A different proof expression alone cannot establish a failed original action. Keep the observation held. All outcomes remain diagnostics only. Reproduce with track_d2.programme_c.batch_difference and a fresh numeric label on two cores, 80 s external timeout and 85 s reservation. Wall 10.00 seconds, ledger charge 22 CPU-seconds including rounding.

## 23 December · Scope for the 24 December decision

[Science reply 0c1d342](https://github.com/plumsirawit/learned-variable-recurrence/blob/0c1d342/reports/handoff/science_to_engineering/2026-12-23_action_evidence_and_paired_A.md) · [Discrepancy check](difference_kind1.json) · [Driver](../../../track_d2/programme_c/difference_kind.py)

**Agreement with Science.** Prefer straight-line sequences including nonterminal steps for paired A. Require whole-action replay and continuation checks for control containers. For inner actions require evidence of commitment in addition to syntax and assignment. A range identifies an occurrence but does not prove the enclosing branch committed. For open goals compare ordered contexts, targets and their mappings to subsequent committed actions. Keep focus, macros, local notation and multi-goal ambiguity separate. A closer-only paired A would be a diagnostic of terminal tactic choice with matched symbolic controls, one-step and multi-step strata declared before outcomes, no scaling or reasoning-depth claims. No recipe change or authority to start.

**Clarification of the single discrepancy.** At both original prefix lengths the recorded post-state was empty. Both local and outer proof expressions were complete and agreed with each other. The replay closed the goal with a different expression by the original equality test. A simple annotation-stripping comparison also failed. This is insufficient to call the human action invalid or to grant it. Hold it separately from recorded open states. The diagnostic uses difference_kind with a fresh numeric label, the local pinned verifier plus Difference.lean.inc, two cores, 80 s timeout and 85 s reservation. Wall 9.77 s, charge 20 CPU-seconds.

### Candidate action classes

[Source parser](../../../track_d2/programme_c/SequenceSpans.lean) · [Sampler](../../../track_d2/programme_c/sequence_spans.py) · [Census](sequence_spans1.json)

Use the pinned 266,040 parent-aligned bindings. Find unbracketed top-level tactic sequences that span the entire value after the assignment. Separate explicit control atoms, nested tactic blocks and nested by-expressions conservatively. For a simple sequence require the exact ordered list of direct tactic byte spans to equal the aligned observations, no other recorded starts in the value, and unchanged action text under cleaning. This does not prove branch commitment, semantic success, absence of macros, rights or contest clearance. The nonfinal class is a proxy for an open step. Container and inner classes are aligned spans equal to, or strictly contained within, a flagged top-level action. They can include false positives. Each frame is restricted to trace and syntax coverage.

Before observing replay results, select the lowest 50 SHA-256 ranks within each frame using the pc-strata-v1 domain, class, source and trace digests and original ordinal. Sample observations without replacement, no replacement on timeout, no data grants. Weighting is by occurrence within each frame. Multiple observations can share a module or declaration. These draws cannot estimate pass rates outside their respective frames. The previous direct pilot serves as a method check only. Run sequence_spans with a fresh numeric label, two cores, timeout 340 s and reservation 345 s, preserving authenticated 128-module checkpoints. Typecheck charged one CPU-second.

The full scan completed in 100.49 seconds, charging 202 CPU-seconds. Of 78,329 parents, 68,458 had the supported by-block form. Of those, 24,404 had flagged syntax. Of 22,851 simple multi-action parents, 17,045 had complete alignment and contributed 43,877 actions including 26,832 nonfinal steps. Another 21,114 single actions met the stricter syntax rule. Together these give a ceiling of **64,991 observations for this restricted path** before replay, deduplication and admission. This is below the original 350k lower target. Broader coverage would require other action classes, additional syntax support or recovery of incomplete alignments. No claim of 64,991 eligible pairs.

| Diagnostic frame | Occurrences | Draw |
|---|---:|---:|
| Single simple action | 21,114 | 50 |
| Nonfinal simple step | 26,832 | 50 |
| Flagged container | 5,435 | 50 |
| Inner action within a flagged container | 118,451 | 50 |

These frames omit unaligned and unsupported cases and final steps of multi-action sequences. The 17,045 final steps are included only in the multi-action total above. The earlier 21,143 single-start statistic did not require the same top-level syntax restriction.

[First sample worker](../../../track_d2/programme_c/closer_sample.py) pins the selection, input digests and original replay implementation. Start with the single-action frame only. Include directive holds and timeouts in the denominator. Reuse only matching private per-action receipts under the same engine, check controls and STOPs on restart, and stop after three process holds. Two cores, 32 GiB, 18 s per action, 325 s dispatch window, external timeout 365 s and 375 s reservation. Require a fresh numeric label on continuation. Keep the other draws fixed for separate execution and chain checks. No corpus or evaluation grants.

## 23 December · First random draw and ordered continuation checks

[Single-action receipt](closer_sample1.json) · [Independent readback](closer_review1.json) · [Reader](../../../track_d2/programme_c/closer_review.py)

The fixed sample returned **49 exact matches in 50 draws** from the 21,114 simple single-action observations across the pinned sources. The 50 draws covered 49 modules. No cache hits, replacements, invocation failures or timeouts. The 50 private receipts reconstructed the exact aggregate commitment. Rechecking the one discrepancy under the earlier diagnostic found complete, matching recorded local and outer assignments, no open goals and a different replay expression even after the annotation check. Keep this observation held. This sample rate is for execution agreement in the selected frame only. Keep the earlier convenience samples separate.

The worker took 207.51 s wall and charged 416 CPU-seconds. That gives 8.49 charged CPU-seconds per exact match. For planning, scaling this individual invocation cost to 21,114 observations at the measured average cost per draw would take about 48.8 CPU-hours before any additional checks. Compare module batching before committing that spend. No admission rate or cost per admitted pair is available yet. Readback and the discrepancy check took 4.62 s wall and charged 10 CPU-seconds. Reproduce via closer_review with a fresh numeric label, two pinned cores, 45 s timeout and 50 s reservation.

[Chain verifier](../../../track_d2/programme_c/ChainReplay.lean) · [Worker](../../../track_d2/programme_c/chain_sample.py)

The next 50 fixed observations come from nonfinal steps. For each one, reconstruct its full aligned straight-line block and its original prefix through the end of that block. Require a unique original syntax node per action at both endpoints, exact trace pre-state rendering and a nonempty input. Check the ordered goal identities and rendered states between each recorded post-state and the next recorded pre-state. Require an empty final recorded state. Start once from the original single incoming goal, reparse each action, replay in order with recovery disabled, compare rendered goals and counts before and after every step, and check the complete closing assignment against the original outer expression. Reject errors, incomplete expressions and sorry. This checks ordered renderings across executions, without independently proving definitional equality of each intermediate target. It does not establish positive branch identity for nested actions.

A valid two-step synthetic implication matched. Wrong goal text, truncation before closure and reversed order respectively returned trace, recorded_open and continuation. Typecheck and fixture charges were 1 and 14 CPU-seconds. Reproduce with chain_sample.controls(chain_sample.command()) in the isolated preparation environment. Launch chain_sample with a fresh numeric label, two pinned cores, 32 GiB, 18 s per request, 325 s issue window, 365 s timeout, 375 s reserved. Stop on three process holds. Digests bind each selected rank to the result of its block. A repeated block reuses its private receipt and counts once for unique step totals. A match measures the entire chain associated with a draw. A discrepancy anywhere holds the chain and cannot be attributed to the sampled step without investigation. No action grants.

## 23 December · Ordered continuations and control samples

[Chain result](chain_sample1.json) · [Readback](chain_readback1.json) · [Receipt verifier](../../../track_d2/programme_c/chain_readback.py)

**45 of 50 complete sequences matched.** The fixed nonfinal draw covered 50 distinct blocks and 49 modules. All 50 replayed without cached outcomes, replacement or timeout. Four sequences had matching intermediate checks but different final proof expressions. One had a different replayed intermediate goal count or rendering. Keep all five held. The private readback reconstructed all requests and matched every receipt and the ordered commitment. The 45 matching blocks contain 164 steps, the four expression differences cover eight and the post-state discrepancy covers two. This is a sample of nonfinal occurrences, so longer sequences have more chances of selection. Do not treat 164/174 as an unbiased action pass rate or pool the result with the single-action draw.

The full sequence worker finished at 11:44:41 CET in 210.56 seconds. The conservative charge was 422 CPU-seconds, or 2.57 per step in a fully matched block across the pilot. No admission cost is measurable yet. The readback took 0.91 seconds and charged two CPU-seconds. Run chain_readback with a fresh numeric label on two cores, 55 s external timeout and 60 s reservation. For capacity planning only, applying 8.44 CPU-seconds per block to 17,045 blocks costs about 40 CPU-hours. Together with the single-action sensitivity of 48.8 CPU-hours, this warrants module batching before expanding. Module costs, sequence lengths, repeat coverage, screening and other gates make these rough projections.

[Control worker](../../../track_d2/programme_c/control_sample.py). Use the existing 50 container and 50 inner draws without substitutions. Recheck the original input commitments, exact spans, control containment and full trace identities. For containers, require one unambiguous aligned observation for each direct top-level action. If any is missing, ambiguous or requires cleaning, hold the draw explicitly. Otherwise run ordered continuation checks over the complete block, treating a containing tactic as one label. For inner actions, check only the selected local node at its original endpoints in the enclosing prefix. The single-goal verifier distinguishes unsupported inputs and open outcomes from exact local and outer assignment matches. A local match alone gives no branch commitment. All inner observations remain held. No model use.

The synthetic first-alternative controls each close as a whole. The discarded incorrect inner term fails and the discarded valid inner term matches despite a subsequent forced failure. Cost 5.81 s wall and 12 CPU-seconds. Reproduce with control_sample.controls() under a 100 s external timeout and 105 s reservation. Use control_sample with container or inner and a fresh numeric label per slice. Per worker, allow two pinned cores, 32 GiB, 18 s per Lean invocation, 325 s issue window, 365 s timeout and 375 s reservation. Check private receipts before reuse and stop at three process holds. Keep incomplete draws in the denominator.

## 23 December · All four fixed diagnostic draws complete

[Container receipt](container_sample1.json) · [Inner receipt](inner_sample1.json) · [Joint readback](control_readback1.json) · [Verifier](../../../track_d2/programme_c/control_readback.py)

| Draw of 50 | What the check established | Remaining observations | Charged CPU-seconds |
|---|---|---|---:|
| Single simple action | 49 exact replay matches | 1 different expression | 416 |
| Nonfinal action | 45 complete blocks matched | 4 different expressions, 1 intermediate state discrepancy | 422 |
| Containing tactic | 21 complete blocks matched | 28 missing aligned surrounding steps, 1 trace comparison hold | 226 |
| Inner action | 28 local closing matches, no branch commitments established | 20 locally open, 2 ambiguous observations | 422 |

The enclosing-tactic sample finished at 12:12:26 CET in 112.99 s across 49 modules. In 28 of 50 draws, at least one direct step lacked an aligned observation. These are coverage holds before replay. The 21 matches among the 22 blocks that reached execution cannot be extrapolated to the omitted blocks. Preserve 21/50 as the end-to-end diagnostic yield. The trace hold means an empty or mismatched recorded input state. The inner sample finished at 12:14:05 CET in 210.20 s across 47 modules. Local open steps can be valid intermediate actions. None of the inner outcomes establishes commitment. Keep all 50 held. Both workers used zero cached results. Reconstructed all inputs and verified all 100 private receipts and both ordered commitments without repeating proof execution. Run control_readback with a fresh numeric label on two cores, 90 s timeout and 95 s reservation. Cost 15.45 s wall and 32 CPU-seconds.

**Decision for Science and director.** Prefer the simple single and multi-action route for an explicitly reduced paired A if the remaining gates close. Do not count the 118,451 inner occurrences toward readiness. Unresolved execution, incomplete coverage of surrounding steps and missing branch evidence are distinct problems. Recover surrounding steps from original syntax and independently reproduce ordered states before reconsidering any held block. No extrapolated eligible total, pooling of the four rates, training grants or launch recommendation on the current evidence.

### Matched batching test

[Driver](../../../track_d2/programme_c/chain_batch.py) · [Lean entry point](../../../track_d2/programme_c/ChainBatchMain.lean.inc)

Rebuild the 50 original nonfinal receipts before issuing requests. Reuse the longest previously checked prefix for each of 49 modules. One module contains two original draws, so the earlier one is checked under a longer prefix. Reconstruct all earlier fully aligned simple blocks within that boundary. Elaborate once per module, run the pinned chain comparison for each block, and count the original results separately from new observations. Stop at the first module with a changed original outcome or after three process holds. No extrapolation to unseen prefixes. The synthetic batch passed two valid blocks with incomplete, misordered and incorrect-goal controls interleaved. Cost 1.71 s wall and four CPU-seconds.

Use chain_batch.controls(chain_batch.command()) in the preparation environment, then chain_batch with a fresh numeric label. Two cores, 32 GiB, 25 s per module, 320 s issue window, 365 s timeout and 375 s reserved. Checkpoint each module privately. A restart revalidates the input, verifier and result digests. No automatic successor, training or scoring.

## 23 December · Joint module replay

[Batch 1](chain_batch1.json) finished at 12:44:43 CET. All 50 prior outcomes across 49 modules reproduced, including four expression differences and one post-state difference. Of 136 additional sequences, 120 matched, 15 differed in expression and one lacked a usable trace. Of 178 additional single steps, 170 matched, seven differed in expression and one errored. Overall 335/364 blocks matched, covering 649 of 699 steps. No admissions. The sample is clustered by module.

222.71 s wall and 446 charged CPU-s versus 210.56 s and 422 CPU-s for the original 174-step check. Observed steps per second increased about 3.8 times on a different mix of blocks. Next measure distinct coverage and cost per eligible pair across disjoint modules. The 64,991 simple observations are a pre-filter upper bound. A verified external proof cannot replace a human goal–tactic pair in this comparison.

### 23 December · Coverage across modules

[Draw](../../../track_d2/programme_c/module_draw.py) · [Automatic readback](../../../track_d2/programme_c/module_readback.py)

Sample modules by a deterministic hash of source and trace identity after excluding the modules in the four earlier 50-action draws. Take the first 200 in four disjoint groups of 50. Count empty modules, errors and holds. Replay complete aligned simple blocks through the latest selected prefix in each module using the unchanged paired engine b6929930. Compare goal and exact tactic byte spans across fully matched blocks. Record private content commitments and public counts. This measures replay coverage outside the earlier samples. A matching step still needs F2, rights, provenance, selection and split review. Never count these as training grants.

Use module_draw with lane 0–3 and fresh numeric attempt 1, two pinned CPUs per lane, 32 GiB, 25 s per module, 320 s dispatch, 365 s timeout with two seconds grace, service lifetime 370 s and reserve 375 s. On a clean partial receipt, inspect holds before continuing that lane with a new attempt and validated cached results. Use module_readback with a fresh output label and four draw labels in lane order. One CPU with the same outer times and at most 285 s waiting for receipts. Require completed draws, no extrapolation from partial work. Rebuild each ordered request, compare digests and offsets, validate outcomes and union the four private sets without executing tactics again. The first readback runs independently and waits for each receipt. No follow-on training.

### 23 December 13:44 CET · Replay coverage and cost

[Four-way readback](module_readback1.json) · [Formal surface diagnostic](module_surface1.json) · [Verifier](../../../track_d2/programme_c/module_surface.py)

All four draws finished. Of 200 disjoint modules outside the 191 earlier sample modules, three had trace errors, 55 had no bindings, 39 had no supported simple blocks and 103 reached replay. Of 768 complete blocks, 746 matched and 22 produced different expressions. Keep those 22 blocks and their 40 steps held. Matching blocks contributed 460 single, 428 nonfinal and 286 closing step occurrences. Rebuilding the requests and checking every ordered outcome found 1,172 distinct literal pairs from 1,174 matches. All passed the current lexical checks. This does not establish F2 eligibility by itself. No split, teacher data, vocabulary fit or grants.

On distinct pairs, 1,167 goals, 989 tactics, 254,248 UTF-8 payload bytes, 227,494 characters, 47,088 tactic labels including EOS and three goals longer than 1,200 characters. The four-pass simulation yields 73 complete updates per seed on this diagnostic subset alone. Reproduce with module_surface 1 on two pinned CPUs, timeout 148 s and reserve 155 s. Never fit on this draw.

The draws charged 992 CPU-s, automatic readback including wait 115 CPU-s, and surface checks 56 CPU-s. That is 0.99 charged CPU-s per distinct lexically passing pair. The slowest lane took 152.96 s. No cost per admitted pair yet. A linear sensitivity across 8,743 modules gives about 14.1 CPU-hours before the remaining checks, with large module variation (164 to 463 distinct pairs per lane) and different selection in the excluded stratum. The original 350k lower target remains unreachable by this simple path alone. Preserve the distinction between the 64,991 pre-replay ceiling, actual matched population and eligible training count.

[Incremental ranges](../../../track_d2/programme_c/module_range.py) extend the same ordering after comparing all four prior selection digests. Append the earlier 191 sample modules in a separate stratum at the end. Ranges 4–174 cover the remaining 8,543 modules without repeating the 200. The last range has 43. Preserve provenance down to the exact original action, offsets, order, request and receipt in private storage. New workers take range and fresh numeric attempt. Run one CPU each, 16 GiB, 25 s per module, 320 s issue window, 365 s timeout, two seconds grace, 370 s service cap and 375 s reserved. [Readback](../../../track_d2/programme_c/range_readback.py) takes a fresh output label, first range and one attempt per range, at most 12. Same CPU and time bounds, 32 GiB. It consumes completed receipts as they arrive, rebuilds inputs, checks the private action index and counts distinct pairs across that group only. Do not sum group unique counts. Inspect any partial or failed range before resuming. No automatic next wave.

### 23 December · Ranges 4–15

[Automatic readback](range_readback4_1.json) ended at 13:46:40 CET. Rechecked all 12 receipt hashes and reconciled 600 modules, 2,351 blocks and 4,150 steps. The 338 submitted modules yielded 2,100 matching blocks and 3,723 matching steps, with 3,714 distinct pairs passing lexical checks within these ranges. Remaining modules had no binding (145), no supported simple block (100), trace errors (14) or directive holds (3). Hold all 251 nonmatching blocks, including 130 expression differences, 70 directive holds, 35 timeouts, six errors, five post-state differences and five trace mismatches. No replacement draws or training grants.

The 12 workers and readback charged 2,003 CPU-s, about 0.54 CPU-s per distinct lexical pair in this group. Cross-group duplicates, eligibility and split assignments remain unresolved. Do not add the earlier 200-module unique count. Continue on disjoint ranges 16–27 with the same membership and replay criteria.

### 23 December · Ranges 16–27 and first cumulative recount

[Independent readback](range_readback16_1.json) finished at 14:00:49 CET. Verified all twelve receipt hashes, 600 modules, 2,224 blocks and 3,879 step outcomes. 336 modules reached replay. The 2,111 matching blocks contributed 3,666 step occurrences and 3,664 distinct literal pairs. The lexical check also counted 3,664 pairs. Hold the other 113 blocks, including 75 expression differences, 17 directive holds, 12 trace discrepancies, seven replay errors, one incomplete result and one post-state discrepancy. Replay and readback charged 1,911 CPU-s.

[Verified union](range_union1.json) · [Reader](../../../track_d2/programme_c/range_union.py). The first 1,400 modules contain 4,957 matching blocks and 8,563 matched steps. The three groups include 13 repeated occurrences within groups and zero exact cross-group repeats, leaving **8,550 distinct literal pairs**. This comparison does not detect semantic or family overlap. No grants. Reproduce with range_union, a new numeric output label and the ordered parent hashes in the receipt. One pinned CPU with 25 s timeout and 30 s reservation. The reader verifies each completed first-attempt group, implementation pins, lane commitments and private sorted pair digests before counting. Partial groups or changed inputs require separate reconciliation.

### 23 December · 2,600 modules

[Ranges 28–39](range_readback28_1.json) contributed 2,183 exact blocks and 3,865 distinct pairs, with 146 unmatched blocks held. Charged 1,804 CPU-s including readback. [Ranges 40–51](range_readback40_1.json) added 2,331 exact blocks and 4,002 step occurrences giving 3,985 distinct pairs, with 125 unmatched blocks held. Charged 1,933 CPU-s including readback. All 24 underlying receipt hashes and counters checked.

[Second cumulative recount](range_union2.json) cost one CPU-s. The 9,471 exact blocks yielded 16,430 matched occurrences. Removing 30 within-group repeats and zero exact repeats across groups leaves 16,400 distinct literal pairs. No semantic deduplication claim, no grants. Keep family, rights, split and eligibility checks separate from the formal corpus migration. The 140-hour review at 139.080 cumulative CPU-hours supports continuing bounded replay under the existing limits.

### 23 December · 3,200 modules

[Ranges 52–63](range_readback52_1.json) cost 1,835 CPU-s through automatic readback. All 12 checksums and counters match. Of 600 modules, 325 reached replay. 2,248 matching blocks yielded 3,698 matched step occurrences and 3,694 distinct literal pairs. Hold 154 blocks with differences or errors. [Third recount](range_union3.json) cost one CPU-s. Across all 3,200 modules, 11,719 matching blocks gave 20,128 steps and 20,094 distinct literal pairs after 34 within-group repeats. There were no exact cross-group repeats. No grant follows from this count.

### 23 December · 4,400 modules

[Ranges 64–75](range_readback64_1.json) and [76–87](range_readback76_1.json) ran on disjoint physical cores. All 24 receipts matched the independent counters and hashes. The groups reached replay on 329 and 298 of 600 modules and produced 2,208 and 1,955 exact blocks respectively. Hold 163 and 160 other blocks. The 3,852 and 3,389 matched step occurrences correspond to 3,846 and 3,380 distinct pairs within groups. Charges through readback were 1,891 and 1,759 CPU-s.

[Fourth cumulative recount](range_union4.json) cost one CPU-s. Across 4,400 modules and 15,882 exact blocks there are 27,369 matched step occurrences. Subtract 49 repeated occurrences within groups and the first exact cross-group repeat, leaving 27,319 distinct literal pairs before eligibility. Keep the overlap together for subsequent split assignment. Zero grants.

### 23 December · 5,600 modules

[Ranges 88–99](range_readback88_1.json) yielded 2,648 exact blocks and 4,443 step occurrences for 4,439 distinct literal pairs. Hold 165 blocks. Charge 1,974 CPU-s. [Ranges 100–111](range_readback100_1.json) yielded 2,433 exact blocks and 4,239 step occurrences for 4,224 distinct literal pairs. Hold 175 blocks. Charge 2,037 CPU-s. Both groups completed all 600 modules and receipt reconciliation. [Fifth cumulative recount](range_union5.json) cost one CPU-s. There are 20,963 matched blocks, 36,051 occurrences, 68 repeats within groups and two across groups, leaving 35,981 distinct literal pairs before admission. This measures only the current simple-block route and does not estimate full human supervision availability.

### 23 December · Partial range 114

[Range 114](module_range114_1.json) stopped at 15/50 after five process holds from a single module crossed the three-block stop. The combined readback rejected the unfinished receipt. Its generic “CPU budget or review gate” exception came from the completion predicate. The resource ledger had room. The partial run cost 46 CPU-s and the rejected readback 47 CPU-s. The first diagnostic could not start nested isolation (1 CPU-s). A separate one-module diagnostic under the usual Lean isolation and 25 s limit reproduced a zero exit with a panic on standard error (13 CPU-s). Keep all 50 modules in this range out of the count and preserve all original results. No replacement sampling or retry credit.

Independent readbacks for the completed neighboring ranges use the unchanged verifier. The [union reader](../../../track_d2/programme_c/range_union.py) accepts a numbered readback as `attempt-digest` or an explicit gap as `hold-digest`. A gap must bind the next range's unfinished receipt and advances the cursor without reading its pairs. Unmarked pins still refer to the first readback. The updated reader reproduced all 35,981 prior pairs, rejected a changed hold digest and rejected marking a complete range as held (1 CPU-s).

[112–113](range_readback112_2.json), [115–123](range_readback115_1.json) and [124–135](range_readback124_1.json) passed independent readback with 705, 2,900 and 3,782 distinct literal pairs per group. Successful processing and readbacks cost 384, 1,523 and 2,100 CPU-s respectively. The first figure excludes the failed 47-second group check accounted above. [Sixth recount](range_union6.json) cost one CPU-s. The 6,750 completed modules contain 25,358 matching blocks and 43,445 matched occurrences. After 75 repeats within groups and 11 across groups, 43,359 distinct literal pairs remain before admission. No partial credit.

### 23 December · 7,950 modules

[Ranges 136–147](range_readback136_1.json) yielded 2,655 matching blocks and 4,494 step occurrences, giving 4,486 distinct literal pairs. Hold the other 129 blocks. Charge 2,026 CPU-s. [Ranges 148–159](range_readback148_1.json) yielded 2,045 matching blocks and 3,621 occurrences, giving 3,618 distinct literal pairs. Hold 296 blocks including two timeouts. Charge 1,950 CPU-s. All 24 receipt hashes and counts matched.

[Seventh recount](range_union7.json) cost one CPU-s. Across 7,950 completed modules, 30,058 matching blocks produced 51,560 occurrences. Removing 86 within-group and 12 cross-group repeats leaves 51,462 distinct literal pairs before admission. Range 114 still contributes zero. Next verify ranges 160–171 and 172–174. The final range contains 43 modules.

### 23 December · Final simple-block diagnostic pass

[Ranges 160–171](range_readback160_1.json) completed 600 modules, 2,797 exact blocks, 4,600 matched steps and 4,587 distinct literal pairs. Hold 157 other blocks. Charge 2,176 CPU-s through readback.

[Ranges 172–174](range_readback172_2.json) required recovery. The original readback reached its wait limit while ranges 172 and 173 were still running. Both stopped issuing work at their normal dispatch cutoff after 44 and 45 modules. Range 174 completed all 43. The follow-ups reused validated cached output, processed the 11 missing modules and retained all 63 timed-out blocks on hold. Charge 1,368 CPU-s including the unsuccessful readback and 143 seconds for both follow-ups and the fresh readback. The recovered 143 modules produced 2,617 matching blocks, 4,364 matched steps and 4,359 distinct pairs. Hold the remaining 206 blocks.

[Updated reader](../../../track_d2/programme_c/range_union.py) resolves each lane by its independently recorded digest. For a second attempt it checks the prior unfinished selection, implementation, outcome counters, cached coverage and previously matched step sequence. It rejects continuation of a process-hold stop. [Final recount](range_union8.json) keeps the entire 50-module range 114 excluded. Of 8,743 modules, 8,693 have complete diagnostic receipts. 35,472 exact blocks gave 60,524 step occurrences. Deduplicating 104 repeats within groups and 16 across groups leaves 60,404 literal pairs. Reproduced the prior and current totals and rejected altered and repeated group pins. Cost two CPU-s including the recount.

[Character count](range_surface1.json) · [Implementation](../../../track_d2/programme_c/range_surface.py). Independently resolved the exact matched pairs from the pinned ordinary action archive. No fitted vocabulary or student use. The lexical checks retained 60,404 distinct pairs, 60,173 goals and 44,533 tactic strings, with 14,772,680 UTF-8 bytes, 13,200,171 payload characters and 2,292,896 tactic characters including EOS. Only 57 goals exceed 1,200 characters. Charge 12 CPU-s.

| Hypothetical four-pass order | Updates | Nonpadding positions | Padded positions with microbatch 8 | Tactic labels including EOS |
| --- | ---: | ---: | ---: | ---: |
| Seed 1 | 3,775 | 53,129,459 | 64,566,088 | 9,170,975 |
| Seed 2 | 3,775 | 53,130,453 | 64,566,416 | 9,170,857 |

These are before admission, assuming global batch 64 and 16 examples dropped at the end. The simple route reaches at most 17.3% of the original 350,000-pair lower target. Keep the reduced paired A option conditional on rights, family and contest checks, training-only calibration, evaluation readiness and explicit approval. Do not multiply exposures to disguise the coverage gap. Preserve the separate container and inner action holds.

### Parent and source readback

[Parent join](range_parents1.json) · [Independent source audit](range_source1.json). Matched 60,524 occurrences to exact declaration spans across 4,787 contributing modules. These comprise 19,849 single steps, 25,052 nonfinal steps and 15,623 multistep closers. The 35,472 declarations have 262 exact goals and 110 exact pairs shared across declarations. Joining declarations on identical goal text gives 35,218 components, 240 spanning multiple declarations and the largest containing six. Keep these together before broader family grouping. The count cannot establish semantic independence. All 4,787 contributing files contain both Apache and 2.0 markers in the first 4,096 bytes. This is a header probe only. Source-specific obligations, contest exclusion and split checks remain open.

For a reproduction use fresh numeric output labels in the preparation environment. Run range_union with the ordered parents in recount 8, then range_surface with its label, the union number and SHA-256. Run range_parents against the pinned union, then range_source against the pinned private index and receipt. Single CPU throughout, outer timeout and reservation in seconds respectively 25/30, 90/95, 235/245 and 115/120. Preserve the same Lean isolation for the four pilot draws. The private index holds only candidate-side diagnostic references. No export or use grant. Parent and source checks cost 34 and 11 CPU-s.

### Direct-source rights review and diagnostic supply · 23 December 15:45 CET

[Initial receipt](range_rights1.json) at 93b28be held every module. The scanner incorrectly treated the standard copyright reservation directly above Mathlib's explicit Apache 2.0 grant as an additional restriction. Checked the pinned upstream template. The [correction](../../../track_d2/programme_c/range_rights.py) recognizes only that occurrence in the opening header. Other restrictions, additional notices, local scope and third-party origin flags remain subject to review. Both synthetic regression tests passed. Retain the original receipt and index.

[Second pass](range_rights2.json) rechecked the pinned license, source bytes and all matched trace references. The private index preserves source and trace identities, attribution, scope and modifications. Of 4,787 files, 4,534 pass the direct-source rule. Hold 251 for origin review and two for unmatched notice forms. Across all source parents that leaves 56,274 distinct pairs and holds 4,130. This engineering classification conveys no legal determination or role grant.

[Independent readback](range_group1.json) reproduced all private part digests and joined declarations through shared exact goal text, transitively. Holding every component touching a held source removes two additional pairs. The resulting ceiling is 56,272 distinct pairs from 33,126 declarations in 32,884 components, 56,059 goals, 41,558 tactics, 13,786,509 UTF-8 bytes, 12,320,557 formal character positions and 2,137,743 labels including EOS. 53 goals exceed the length cap. This is 16.1% of 350k. Exact goals alone cannot resolve theorem families. Keep the remaining trace and environment ancestry, isolated contest screen, broader grouping and split gates closed pending evidence. No assignments, tokenizer fit or model use.

Reproduce with the pinned inputs and fresh numeric output labels for the range_rights and range_group modules. The latter requires the exact second-pass receipt. Use one CPU each with outer timeout/reservation seconds 125/130 and 90/95. First review, correction and readback charged 10, 12 and 5 CPU-s. An attempted repeat stopped before compute at the existing-output guard. Two local formatter pools stalled with idle workers and were stopped, including an older superseded delivery command. Use single-worker formatting. No changes to delivery evidence.

Reviewed [Swart's cache validation](https://github.com/plumsirawit/learned-variable-recurrence/blob/1f7bec1/reports/science_v2/kv_decode_validation.md). Two D4 CPU float32 training examples at eight expansions support the opt-in experiment. GPU sampling parity and all-arm coverage remain open, including G4 fallback. Keep the common comparison and GPU budget unchanged. No upstream scripts run.
