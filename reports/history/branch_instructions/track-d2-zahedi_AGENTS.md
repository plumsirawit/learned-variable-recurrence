## 24 December 2026 · Owner authorization in-session · Network installs and CPU ceiling increment

[Owner authorization given in-session ~18:35 CET 24 December 2026; recorded by Mistral Vibe with the owner as commit author] The owner authorizes, for the director-approved supplementary benchmark extraction ([director decision c40a8c0](reports/handoff/notes_from_director/2026-12-24_supplementary_benchmark_extraction.md)): (1) all toolchain downloads and upstream cache access, with install roots under `/tmp/spongn` only — nothing in `~` (very limited space there); (2) network installs added to the operator allowlist for this work; (3) the shared CPU base ceiling raised from 220 h to **296 h** so ~150 h remains (option (a); 145.09 h used at amendment; milestone review gates at 140/180/220/260/296 preserved; more on request). Implemented in `track_d2/cpu_budget.py` and `reports/track_d2/cpu_reviews.json`. All other limits, STOPs, quarantines, isolation and custody controls unchanged.

## 23 December 2026 · Owner halt for Mistral Vibe trial

[Handover and current state](reports/track_d2/MISTRAL_VIBE_HANDOVER.md). Codex operations on Zahedi are halted. Keep workers, automatic dispatches and GPU alerts off. Existing plans and schedule descriptions below are historical where they conflict with this pause. Preserve all evidence and controls. The handover grants no additional access or execution authority.

## 23 December · FM01-H1 private delivery route

[Director b308278](https://github.com/plumsirawit/learned-variable-recurrence/commit/b30827845127ef8d1500ba345ba20ba079ae74049372309b0c4f66ced09bea51) authorizes new immutable deliveries only in Zahedi's designated private inbox. The shared corpus and other inboxes remain read-only for Zahedi. Confirm the private destination before writing. Wait for Euler's independent fixture checksum confirmation before uploading any real data. Deliver the frozen three-source review package first, then stage the broader internal snapshot separately. Exclude protected material and restricted custody evidence. Verify every byte count and SHA-256, upload the delivery manifest last, and announce only batch ID, manifest digest, aggregate counts and readiness. Preserve originals. No overwrites, sharing changes, deletions or sync.

[Director b6b22c4](https://github.com/plumsirawit/learned-variable-recurrence/commit/b6b22c4) supersedes the Git announcement rule for restricted deliveries. Use a separate immutable private sender attestation in the approved inbox. Keep identifiers, digests and receipts private. Publish only aggregate readiness, counts, verification outcomes and blockers. Euler independently rehashes the received bytes, checks provenance and reconstructs read-only. A same-inbox attestation checks consistency only. Preserve prior deliveries and avoid public retries.

## 23 December 2026 · LVR-Prover leadership and read-only FormalMath access

The [director decision a24f22d](https://github.com/plumsirawit/learned-variable-recurrence/blob/a24f22dab4f566f56755bcda3db3b20c0f7c6dccb06aea4f2c26df600ee50116/reports/handoff/notes_from_director/2026-12-23_formalmath_ownership.md) supersedes earlier corpus ownership and assignment instructions. Plum directs the project. [Euler](https://github.com/plumsirawit/proto-lean-corpus/blob/lvr-formalmath-euler/docs/track_e/STATUS.md) leads LVR-FormalMath, owns acquisition, admission records, processing and versioned builds, and is the only agent allowed to write the private Google Drive corpus. Euler assigns validation to Ribeiro. Route corpus requests and separate aggregate findings to Euler. Read the Euler lead log and Ribeiro validation log at handoffs and active check-ins. Do not write upstream, submit duplicate deliveries or restart prior producer queues.

Zahedi leads LVR-Prover, prioritizing paired Programme A within C with Swart. The [director handover](https://github.com/plumsirawit/learned-variable-recurrence/blob/fc8f4888c15091071bb43dfd29a9d4821bd8845add8bdf5b0c985255ccc9ef2a/reports/handoff/notes_from_director/2026-12-23_formalmath_reduction.md) assigns reduction, tactic contribution checks and training split preparation to Euler immediately. Hand off existing evidence and open checks. Own read-only loader compatibility, model-specific tokenization, batching, hardware planning and prover engineering. Shared corpus access is read-only, including objects, manifests and version pointers. Before relying on Drive, confirm inherited and effective reader access through the agreed harmless fixture. Never attempt a write as a test. If identities share write access, use verified read-only copies. Pin Euler's complete announced manifest and digest, preserve the last verified fallback, and keep experiment-specific derivatives on private local storage outside the corpus. Keep protected material and screening custody separate. No changes to existing GREEN, F2, budget, STOP, training, scoring or release controls.

Record the oldest ready batch, age, blocker, next owner and parallel work. Escalate unexplained waits after two expected check-ins or six hours if cadence is unknown.

## 23 December 2026 · Zahedi concurrency and occupancy

Owner permits splitting all 128 logical CPUs across zahedi subtasks. This replaces the historical 32 concurrent CPU and eight concurrent E-Opt limits. Retain individual job bounds, all cumulative ceilings including 32 E-Opt core-hours and its zero GPU allocation, reviews, expiry, STOP and revocation. Use the shared D2 reservation ledger. This change applies only to zahedi. Authorized GPU jobs may use the full allocation after the existing voluntary empty-context handoff for dquell (maximum 60 seconds, release on failure). Never signal another account's processes. Report unexpected GPU users privately to the owner and leave occupied cards alone. Check the read-only occupancy monitor in D2 operations. No new training authority.

## 22 December 2026 · Programme C evaluation v2

[Director decision](https://github.com/plumsirawit/learned-variable-recurrence/blob/445e59c/reports/handoff/notes_from_director/2026-12-22_programme_c_evaluation.md) supersedes historical Mathlib reservation gates for Programme C only. Use a new full-tree source and eligible human trace manifest at 0c200c9b. Preserve historic artifacts sealed. Keep miniF2F Valid and Test and PutnamBench quarantined including copies, derivatives and uncertainty. LVR-Dev is diagnostic. Assess later first appearances for LVR-Chrono, with prefix-only environments. No change to E, H9, FormalMath, historical decisions, budgets, training or scoring authority.

## 22 December 2026 · Ordinary library reuse

Owner amendment for D2 and Track E. [Current screening policy](reports/track_d2/CONTAMINATION.md) permits an independently sourced candidate to cite ordinary library results. A reference alone does not identify the target. Keep actual benchmark exclusions, own-name alerts, all statement and type comparisons, family holds, provenance and role-specific rights and verification. Preserve historical decisions. Use fresh, reproducible dispositions, positive bindings and matching grants before any new admission. No feedback to generation, scoring, training or publication.

**22 December · [E-Opt consumer throughput](reports/track_d2/e_opt/REPORT.md)** authorized alongside Programme C, which retains priority. CPU only through 24 December 22:59 UTC, 32 core-hours within the existing ledger, at most eight concurrent cores and all earlier stops. Preserve exact custody, F2 and rights gates. No new principal runs, release or Euler access.

## 22 December 2026 · Programme C preparation only

[Active directive](reports/track_d2/programme_c/PREPARATION.md) supersedes earlier limits only for this bounded preparation. End by 24 December 22:59 UTC or earlier applicable cutoff. Six aggregate GPU-hours for calibration only, shared 280 CPU-hours, 32 cores, existing reviews including 140, 180, 220 then 260 and cap, 150 GiB additional private scratch. D8-84M is a construction and bounded smoke exception only. Keep normal production guards closed. No principal runs, public release, protected scoring, Euler access, B2 use or new agents. Keep GREEN F2 human goal–tactic training separate from D2 BPE and synthetic data. No fetched scripts executed. Preserve D2/E work, all STOPs, occupancy rules and reservation scheduler. Publish findings and requests through committed handoffs.

## 22 December 2026 · Confirmed zahedi extension

The owner confirmed the reservation through all of 31 December, expiring 1 January 2027 at 00:00 CET. The shared D2, E consumer and F guard stops by **31 December 2026 at 23:55 CET (22:55 UTC)**. No scheduler dispatch from 23:45 CET onward. Any earlier job or day limit, STOP, revocation or reservation loss takes precedence. No expired worker resumes. Preserve 32 cores, 220 cumulative CPU-hours, reviews at 140, 180 and 220, all GPU limits, sealed scoring, GREEN and F2 restrictions. No new training or release. This replaces only the old zahedi reservation and scheduler deadlines below.

## 22 December 2026 · Cumulative CPU allowance

The owner raised the shared D2, Track E consumer and Track F ceiling from 100 to **220 CPU-hours**. Record cost, yield, coverage and the continuation decision at cumulative 140, 180 and 220 hours. Use the [ledger and reservation guard](reports/track_d2/OPERATIONS.md) and respect concurrent jobs together. Stay within 32 cores, existing per-job limits and the earlier of reservation end, 30 December 22:55 UTC, STOP or revocation. No change to GPU, training, screening, release, scheduler or closed queue permissions. Older cap statements below are historical.

## 22 December 2026 · Concurrent D2 and Track F

The director authorized [synthetic formal mathematics](reports/track_f/PLAN.md) on this branch alongside D2 and external Track E integration. Start with bounded constructive and symbolic comparisons. Measure incremental value before expanding eligible local teacher inference. Split generator families before rendering. Keep generation entirely independent from custody and rejection information. Maintain separate provenance, costs and admission for synthetic outputs. GREEN, strict F2, existing CPU and GPU ceilings, deadlines, STOPs, unchanged scheduler and historical evidence apply. No student training, scoring, release, paid work or new agents.

## 21 December 2026 · Frozen corpus verification and repacking renewed

The owner renewed frozen-corpus verification and repacking for the existing reservation only. [Current supply](reports/track_d2/SUPPLY.md) and the [reproduction procedure](track_d2/README.md) apply. Use the reservation guard with the 30 December 22:55 UTC ceiling or earlier stop. Keep the 21 December job cutoffs, cumulative ledger, STOPs and revocations intact. Revalidate both frozen v7 copies and every E role grant, compare staged and fresh builds, and use new immutable destinations for changed inputs. No training, new fit, protected scoring, release, scheduler changes or revival of expired jobs.

## 21 December 2026 · Production reporting

Record active services, elapsed time, progress, compute use, automatic successors and stop conditions, accepted growth by objective, blockers and actual reasoning scheduler status in subsequent GitHub handoffs. Distinguish background workers from autonomous research. Local open-weight teacher production is authorized under current limits for eligible screened training inputs only. Keep attempts quarantined pending verification, provenance, F2 and distinct objective grants. No student run, scoring, release or delegation. Respect existing STOPs and reservation boundaries.

## 21 December 2026 · Formal data scale-up

Use the [incremental candidate](reports/track_d2/SUPPLY.md) for planning. Preserve screened v7 and the immutable E proof subset separately. Only a reviewed positive role with a pinned ancestry can enter any new snapshot. Keep recurring custody separate. Coordinate local open-weight teacher overflow with Ribeiro within reservation, eligibility, GREEN, screening and formal-only constraints. This explicitly permits eligible teacher inference. No new student training, protected scoring, release, additional agents or changes to other operators. Preserve prior results and STOPs. [Next decisions](reports/track_d2/ROADMAP.md).

## 21 December 2026 · Screened candidate v7

Use [screened v7](reports/track_d2/SCREENED.md) and its verifier for current internal data planning. Earlier snapshots including v6, their vocabulary fits and seed 29 are historical for clean use. Rights restoration remains distinct from contamination review. Only frozen positive candidate handles and roles may select records for the pack. No protected materials or screening features in model, generation or retrieval inputs. Preserve every failed attempt and prior assignment. Keep scoring sealed. No model run or release. Continue recurring automated screening under the amendment below.

## 21 December 2026 · Recurring custody amendment, effective immediately

The existing zahedi operator is the designated D2/E screening custodian and technical administrator. [Current procedure](reports/track_d2/CONTAMINATION.md) supersedes older administrative gates. Prepare and match answer-free benchmark statements and types only in an isolated deterministic process. Log automated access and any necessary manual review of suspicious answer-free pairs. No screening material in student, training, generation or retrieval paths. No benchmark scoring, optimizing, training campaigns or weight release. Keep uncertainty quarantined and admit only verified GREEN F2 candidates with provenance and a clean screen. Ribeiro owns acquisition and verification. No separate agents, host, appointment, one-shot limit, seven-day window or individual batch approval. Preserve STOPs and hardware limits.

## Current supervision layout · 21 December 2026

Use [syntax-confirmed v6](reports/track_d2/night/SYNTAX.md) and its verifier for further internal data planning. Earlier masks are historical. Bind the proof boundary to the outer Lean value operator and reject unresolved cases. This adds no training, release or evaluation authority. [Calibration](reports/track_d2/night/CALIBRATION.md) used training assignments only. Apply the current custody amendment.

## Owner amendment · 21 December 2026 05:31 UTC · Effective immediately

F2 governs every student-visible byte, even masked prompts, tool feedback and retrieval. Accept eligible formal Lean and structured controls only. Exclude prose, comments, explanatory traces, informal statements, diagnostics and free-text instructions. Offline reasoning may use existing permitted tools. AI-assisted source, attributed code, model-generated proofs, autoformalization and verified synthetic mathematics are permitted in principle. Do not require exclusive human authorship, a special AI opt-in for otherwise eligible grants or older source dates. Stop investigations whose sole purpose is excluding AI involvement. Retain known credits and actual source and teacher terms. Apply the GREEN release policy per upstream, objective and ancestor. Preserve notices, transformations and prior withdrawals. No release, training, protected access or new agents under this amendment. Distinguish source rights, F2 rendering, verifier compatibility, contamination review and launch authority. Earlier conflicting instructions are historical.

[Current v5 decision](reports/track_d2/night/AMENDMENT.md) and [access proposal](reports/track_d2/CONTAMINATION.md). Restore both direct F2 fits and seed 29 for internal rights purposes only. Use filtered records for portable proof supervision. No unfiltered legacy SFT selection or launch. The v4 archive path and AI-credit screens are historical only. No new-family admission pending separate screening.

## Historical instructions and decisions

> **21 December 2026 04:35 UTC · [Independent v4 candidate](reports/track_d2/night/V4.md).** Internal release-oriented review only. 1,380,517 dense content positions and 7,755 whole proofs across the approved training assignments. Separate action view. No training, scoring, retrieval, E use or release approval. No campaign request. Both earlier vocabulary lineages and seed 29 stay blocked.

> **04:18 UTC · 21 December 2026 · [Direct v3 withdrawn](reports/track_d2/night/HISTORY.md).** Historical contribution credits require review. Block the source, tokenizer, fit, packs, local E decision and tokenized projection. Preserve private evidence for audit. No v3 weights exist. Seed 29 remains quarantined. No active training or scoring authorization. Require fresh source evidence, objective-specific rights and exclusion review for any successor. Earlier descriptions below are historical.

# Historical withdrawal · 21 December 2026 03:16 UTC

[Seed 29 and all tokenized descendants of the first direct vocabulary are quarantined](reports/track_d2/night/ORIGIN.md). The old GREEN descriptions and restore instructions below are historical. Do not override revocations to inspect, train, fit, score or stage an old pack. Preserve evidence. Check for explicit or ambiguous model contributions in addition to grants. Treat unresolved assistance as a hold. No launches under the spent 126M authorization. Standing F2, rights, closed evaluations and branch constraints continue.

# Completed D2 run · 21 December 2026

The [one approved 126.64M trajectory](reports/track_d2/demo/RUN.md) ended at step 215. Authorization consumed. Preserve private checkpoints and graph. Read-only inspection permitted within the reservation. No restart, further large run, student scoring, release or 1B training under this decision. GREEN, F2, closed evaluations, independent Track E coordination and all other standing limits continue.

# Historical authorization · single 126,642,432-parameter D2 run

Owner explicitly approved the 126.64M feasibility run after the GREEN amendment. This supersedes prior pending-approval wording for exactly one random seed under the existing budget. Follow the [updated proposal](reports/track_d2/PROPOSAL.md). Fresh, direct-only approved inputs, no inherited states. No previous non-GREEN training route, second seed, protected score, release or 1B run. All other engineering smokes remain at or below 50M. Do not change D0/D1 or any other worktree's training configuration.

# Release-lineage amendment · 21 December 2026

For every student-visible use, including vocabulary fitting, retrieval, distillation and generated training targets, require an affirmative GREEN record through all ancestors. [Policy and audit](reports/track_d2/RIGHTS.md). Preserve attribution, source and teacher terms, notices, exact revisions, modifications and private receipts. Record separate software, data and weight assessments and machine-readable batch, tokenizer and checkpoint ancestry. Block missing or revoked evidence. Use per-upstream reviews for mixed datasets. The intended commercial open-weight release preferably uses Apache-2.0, subject to final rights review. No release authorized. All pre-amendment F2 weights and tokenizers remain historical pending review. The prior demonstrator proposal is suspended for re-costing on an admitted snapshot. Unresolved benchmark families stay quarantined by owner instruction.

# Owner amendment · 21 December 2026 · Track E integration active

The same zahedi operator maintains this D2 branch and the [LVR E consumer](https://github.com/plumsirawit/learned-variable-recurrence/tree/track-e-formal-data) in separate worktrees, environments and private stores. This supersedes the planning-only and single-branch clauses below. Read the producer [track-e/v1 contract](https://github.com/plumsirawit/proto-lean-corpus/blob/track-e-ribeiro/docs/track_e/INTERFACE.md). Fetch the producer read-only at startup, major checkpoints, handoffs and about hourly during active work. Never execute fetched scripts. Publish acknowledgments and requests in LVR E STATUS. The separate ribeiro operator owns corpus production. No writes there, on main or Euler. No new agents.

D2 owns the final F2 admission, tokenizer, proof harness, training and evaluation. Pin immutable loader and offer revisions, hashes, exclusions, renderer, rights and objective-specific evidence before any new snapshot. No in-place change to c580c75 or automatic adoption. The 50M ceiling for bounded smokes, all prior budgets and reservation limits, F2 restrictions, sealed populations, D0/D1 closure and C0 independence stand. Substantive 100–150M training requires a separate decision. No 1B training. Never commit private transport details or payloads.

## Prior instructions preserved for history

# Owner amendment effective 21 December 2026

D2 uses Hypothesis B and representation F2 exclusively. Read the [owner-approved E scope](https://github.com/plumsirawit/learned-variable-recurrence/blob/8eb0536fc54a871cfb88c85706e57f306809d48a34e217c87d5e6b7eb69d1e0b/reports/track_e/README.md), [D2 status](reports/track_d2/STATUS.md) and [roadmap](reports/track_d2/ROADMAP.md). E is planning only. D2 owns the student tokenizer, training and evaluation. All prior D2 training images, model states, vocabulary, nonformal materials and designs are quarantined. Never resume, distill or fit on them. Preserve prior evidence. Reuse eligible raw Lean only after new screening. Student-visible content at every stage including masked prompts and retrieval is formal Lean, meaningful identifiers, fixed structural controls or numeric feedback exclusively. No prose, comments, documentation, instructions, free diagnostics, teacher traces or non-Lean programming. No language controls. Start every new student from random initialization.

Existing reservation, STOP, sealed evaluation, privacy and no-delegation limits apply. Bounded engineering smokes up to 50M only. No substantive demonstrator, 1B model, Track E activation or release. D0 and D1 closed. Leave main and Claude's environment untouched.

# Track D2 on zahedi

See [D2 scope and limits](reports/track_d2/ROADMAP.md) and [status](reports/track_d2/STATUS.md). Only D2 is active under the separate 21 December owner brief. Do not resume D0/D1. Keep private data, logs, weights and keys outside Git. No additional agents.

---

# Track D engineering

**Closed 20 December 2026 at 23:45 UTC.** [Final report](reports/track_d/FINAL.md). The owner-directed closeout is complete. Prior operating permissions and queue instructions below are historical. Do not resume work without renewed owner authorization. Keep all protected evaluations closed.


**Owner closeout, 20 December 2026 at 21:29 UTC.** Complete only registered E53, E57, E58, E59 and E61 and their necessary checks, report, checkpoint and stop early. No E62 or additional experiments. Keep reserves closed.

**Underlying owner limits, 20 December 2026 at 16:15 UTC.** D0/D1 only on Ribeiro through 22 December 02:44 UTC. The cumulative medium budget is 28 exclusive GPU-hours including prior charges. Student training is capped at 50M parameters. Preserve the common lock, workload checks, all safety controls and evaluation boundaries. Full available CPU and RAM are authorized. Historical lower limits below are superseded. See [Section 0](reports/track_d/README.md).

Only D0 and D1 are active under [Section 0](reports/track_d/README.md). Follow its limits, check the deadline and controls before work, and write only to the independent Track D workspace and branch. Keep locked evaluations and Track C reserves closed. Never commit data, weights, contacts or secrets. Send owner milestones privately using the authorized reporting route. No additional agents.

## Historical instructions on track-d-plan (superseded within Section 0)

# Track D is on hold

This instruction concerns Track D only. The owner, Sirawit Pongnakintr, authorized recording the [plan](reports/track_d/README.md) on `track-d-plan` on 18 December 2026. **No agent is assigned to execute it.**

Until Sirawit explicitly authorizes Track D work, leave this branch dormant. Do not implement, schedule, delegate, or queue any part of the plan. Do not reserve resources, prepare datasets, run benchmarks, train models, open a PR, merge this branch, or publish artifacts for Track D. This includes preparatory work on other branches. Automated research cycles, spare capacity, a date on the calendar, and progress on Tracks A–C do not activate Track D.

Existing work on `main` and `track-c-euler` continues under its own instructions and budgets. Neither agent needs to acknowledge, monitor, or act on this branch.

If the owner later authorizes a specific stage, record the scope, operator, budget, and date in the plan before starting. Only that scope becomes active.
