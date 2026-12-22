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
