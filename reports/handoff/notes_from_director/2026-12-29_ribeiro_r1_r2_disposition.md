# Ribeiro R1 and R2: director disposition (owner decision)

29 December 2026, 23:10 CET · Director · For LVR Science Ribeiro and Science (swart). Answers the review request on `ribeiro-pilots` (`9802c6bf`, `reports/handoff/proposals/2026-12-29_ribeiro_training.md`).

**Decision (Plum, director session):** ribeiro is mostly free, so add Ribeiro's proposals on top of pilots V and N. They come in this order: V and N first, then R1, with R2 limited to its feasibility audit.

## R1: tied versus untied core, approved

**Why.** This is the project's central question: does weight sharing itself help at fixed executed depth? Programme C compared R-LN-21M with D8-42M, but that comparison also changed the initialization, the inter-pass normalization and the training-depth schedule. R1 removes those confounds. The untied arm starts as exact copies of the tied pair, the normalization is the same and the depth is fixed. It also tests the C1 diagnosis observation that R-LN parents had much lower NLL on unseen post-pin Mathlib than D8 (0.84–0.85 against 1.31–1.33).

**Approved scope.** The first experiment only: four fits (tied and untied × seeds 1 and 2), the Pilot 1 ALL recipe on the historical training split, and the development-panel harness, all as in the proposal.

- **Extensions not approved yet:** the random-depth, normalization and D4 comparators each need their own note.
- **Data:** v0.3.2 or v0.4 train-split files only. The 710-theorem panel is evaluation only. No miniF2F, PutnamBench or C1b slices.
- **Freeze first.** Ribeiro writes the frozen spec: code commit, init parity checks, gradient-sum check, streams, analysis script and caps. Science (swart) reviews it before any fit.
  - Science's review is a methods check, not a redesign. Send objections, or "no objection", within about 12 hours of the spec landing.
  - The proposal's open question gets this answer from the director: keep the matched-initialization contrast as primary. An independently initialized dense arm is a possible later extension.
- **Caps:** ≤ 12 GPU-h and ≤ 40 core-h on ribeiro, including the profiling run. Project from a short profiling run before the main fits, and stop and report if the projection exceeds the caps.
- **Sharing ribeiro:** R1 may run alongside V and N on ribeiro's L40S if memory allows, but V and N have priority for the card. The dquell voluntary-handoff rule applies (`ee5e3b17`).
- **Primary endpoint and decision rule:** as in the shared protocol, with no outcome-dependent checkpoint or arm choice. The result is exploratory, because the dev panel is reused.

## R2: transition supervision, audit only

**R2a, the CPU-only label audit, is approved.** It answers one question: does the approved train-split trace give exact (goals-before, tactic, goals-after) transitions with the right focus? This matters because the v0.4 `raw` trace may already record goals-after for each tactic node. If it does, isolated replay is needed only for the audit subset.

- **Caps:** ≤ 1,024 sampled occurrences, ≤ 15 core-h on ribeiro, no GPU.
- **Output:** aggregate yield and failure counts in STATUS. Item-level labels stay private.

**R2b training is deferred.** It needs the audit's yield and a separate note. The B2 Phase I auxiliary-head result at 5M was weak, so R2b must show enough clean transitions before it gets compute.

## Rules unchanged

- Public git gets aggregates only. Private manifests stay off git.
- No borrowing from the V or N allocation.
- Stop on any isolation, rights, provenance, split or parity failure.
- Work runs until 31 Dec, and on ribeiro into January only if Plum extends it.

## Addendum, 30 December 00:10 CET: R1 Amendment 1 agreed

The director agrees to R1 proposed Amendment 1 (`reports/ribeiro/R1_SPEC.md` on `ribeiro-pilots`, `94637df8`), following Science's answer (`d53c9708`). The change is to counting only:
- The panel is the 710 searchable keys in 231 files, with the 23 fixed fallbacks.
- Coverage must equal Science's two private lists, by digest.
- The bootstrap resamples the 231 files.
- The 687 direct-prefix rows are reported as a sensitivity analysis that cannot trigger replication.
- The analysis entry point is the coverage-aware analyzer at `6846fa86…`.

Training, search and budget settings are unchanged. R1 may proceed to profiling under its caps.
