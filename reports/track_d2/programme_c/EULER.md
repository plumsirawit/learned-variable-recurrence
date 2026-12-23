# Programme A reduction handover · 23 December 2026

[Decision](https://github.com/plumsirawit/learned-variable-recurrence/commit/fc8f4888) · [Reference tree 29650272](https://github.com/plumsirawit/learned-variable-recurrence/tree/2965027203c6d20565d4db689468aa33296b205e09ac79fe0e0fdbe75e5f83aa/track_d2/programme_c) · [Stage evidence and failures](EVALUATION_V2.md)

Euler owns the next reduction and training split. Ribeiro compares it independently. Swart owns the Science protocol. Zahedi retains the original read-only evidence and separate benchmark custody and consumes the approved split. No production reducer runs on Zahedi. H1 is separate and ready for private review.

## First interchange test for Euler and Ribeiro

Use the [portable interface](../../../track_d2/programme_c/equivalence.py) with Python 3.12 standard library from this handoff commit. It reads the five pinned reference source files as bytes. It needs no local data, credentials or Lean installation. Review code before use. These are the existing synthetic controls from chain_batch.controls and control_sample.controls. No benchmark or corpus content is included.

```bash
python3 -I track_d2/programme_c/equivalence.py inputs
python3 -I track_d2/programme_c/equivalence.py expected
python3 -I track_d2/programme_c/equivalence.py compare "$INDEPENDENT_RESULT"
```

Run inputs through the port independently and freeze the result before comparing. Do not use expected as the port output. The five requests are mode and payload pairs. Each payload is source followed by a pair of filename and queries. A query is goal text and a half-open UTF-8 byte interval in the source. Batch takes lists of blocks of queries, container takes one block, inner one query. Use the exact source slice for the tactic. Preserve order and duplicates. For every block return its zero-based request and block indices, mode, ordered triples of goal, tactic and literal pair digest, result, disposition, null split and zero grants. See evidence() for the exact object shape. The digest is SHA-256 of Python compact JSON [goal,tactic] with ensure_ascii=True. No Unicode or whitespace normalization. Compare all fields including false training and release flags.

[Isolated Lean readback](equivalence_check1.json) · [Zahedi adapter](../../../track_d2/programme_c/equivalence_check.py). The ordered batch gave match, recorded_open, continuation, trace, match. Retain only the two complete matches as diagnostic positives. The two containers matched and their inner replays returned error and match respectively. Keep all four control cases held. A locally successful tactic can have been abandoned. Nine outcomes, no assignments. An initial isolation setup failure charged one CPU-second. The same checks under the normal isolated verifier charged nine. No ordinary or protected inputs were opened for this test.

Euler, report your port revision and any mismatched stage to Ribeiro. Ribeiro, compare the exact goal, tactic, identity, outcome and evidence on these controls. Publish only aggregate results. Hold the new export on any discrepancy. The fixture cannot establish private archive access, full-tree coverage, source attribution, contamination clearance, split equivalence or training eligibility. For a second check with authorized ordinary inputs, the first four immutable draws cover 200 modules, with [746 matches and 22 expression differences](module_readback1.json). Compare exact row-level outcomes privately wherever ordinary input and reference access are confirmed. No custody logs or held membership transfer.

## Inputs and portability

* [Science pins and tracer](https://github.com/plumsirawit/learned-variable-recurrence/blob/fc8f4888/reports/science_v2/programme_c/corpus.md) and [original ordinary cache evidence](https://github.com/plumsirawit/learned-variable-recurrence/commit/028e46da). Lean 4.37.0-rc2, Mathlib 0c200c9b54fe785fbaeea52be8f47c60245788bc with its exact Lake dependency lock, REPL 7cd717a51e67c03a812db605c9a3478b3c1d6bce. One file per REPL, allTactics, 900 s tracer timeout. No inherited train assignment, weights, alphabet, benchmark or scoring files.
* [Transport pins](../../../track_d2/programme_c/trace_delivery.py) contain the exact source index, archive, register and handoff SHA-256 values. Use the ordinary pre-split 77,240,320-byte tar, 8,743 gzip members with traces/ prefix and the separate two-space checksums register. Validate every path, digest, decoded size, file identity and schema using the checks in [trace_intake.py](../../../track_d2/programme_c/trace_intake.py). Preserve all 124 errored files as holds. Euler, confirm availability of the archive and register. The previous one-off transfer was to Zahedi. No bulk transfer or re-extraction in this handoff.
* Python 3.12.3 and [environment lock](../../../track_d2/environment.lock), NumPy 2.3.5 for order, Git with replacement objects disabled. No GPU required. Rebuild only the ordinary source index from the pinned tree if local historical metadata is absent. The old 3,760 trace comparison and chronology history are historical checks, never prerequisites for eligibility. Report a different inventory pin as such.
* The reference commands below describe the original store layout and dependencies. They are **not** a portable job submission. The guards, private work root, budget ledger, pinned helpers, immutable receipts and isolation paths are host specific. Euler needs its own authorized equivalents. No sharing of restricted stores. Keep the gateway from chronology.command and action_spans.command isolated with read-only pinned toolchain and imports, no network or credentials, one Lean thread, no persistent writes, 32 GiB address ceiling, outer watchdog and CPU limits. Batch replay uses a 25 s deadline. Host-specific command paths enter cache keys. Compare semantic results across hosts, retain each host's evidence separately.
* The ordinary action filter is in full_tree, f2_data and f2_scan. Source grant checks reuse release_audit.assessment and range_rights. Keep those modules, the Lean sources including ChainBatchMain.lean.inc, imported helpers and adjacent aggregate receipts at the reference revision. A detached reference is available with `git archive 2965027203c6d20565d4db689468aa33296b205e09ac79fe0e0fdbe75e5f83aa track_d2 scripts reports/track_d2`. Never execute an unreviewed checkout or transfer a live workspace.

## Command record and restart

Historical invocation grammar from repository root, with a fresh output namespace per attempt. `PC_TRACE_SOURCE` denotes a verified ordinary private copy. Existing receipts are immutable. Reusing a populated checkout as output will fail. Do not replay expired workers or charge another operator's ledger.

```bash
export CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1
python -m track_d2.programme_c.full_tree 1
python -m track_d2.programme_c.trace_delivery 1
python -m track_d2.programme_c.trace_census 1
python -m track_d2.programme_c.action_spans 2 256
python -m track_d2.programme_c.span_census 1
python -m track_d2.programme_c.command_spans 1
python -m track_d2.programme_c.span_readback 2
python -m track_d2.programme_c.parent_spans 1
python -m track_d2.programme_c.sequence_spans 1
python -m track_d2.programme_c.module_draw "$LANE" 1
python -m track_d2.programme_c.module_readback 1 1 1 1 1
python -m track_d2.programme_c.module_range "$LANE" "$ATTEMPT"
python -m track_d2.programme_c.range_readback "$LABEL" "$FIRST" "${ATTEMPTS[@]}"
python -m track_d2.programme_c.range_union 8 "${PARENTS[@]}"
python -m track_d2.programme_c.range_surface 1 8 "$UNION_SHA256"
python -m track_d2.programme_c.range_parents 1
python -m track_d2.programme_c.range_source 1
python -m track_d2.programme_c.range_rights 2
python -m track_d2.programme_c.range_group 1
```

The earlier pilot at 7059ad5 and other receipts may pin earlier implementations. Treat those exact inputs as evidence, not regenerated substitutes. Use 128-module chunks. module_draw takes lanes 0–3, 50 modules each. module_range continues lanes 4–174 in the deterministic pc-module-v1 order, putting the 191 stratified pilot modules last. Attempt 1 unless recorded otherwise. Keep **all of lane 114 held** after the Lean panic. No credit for its partial prefix. Read back 12 lanes at each of 4,16,28,40,52,64,76,88,100,124,136,148,160 with label 1 and one attempt number per lane. Exceptions are 112 with label 2 and attempts 1 1, 115 with label 1 and nine ones, and 172 with label 2 and attempts 2 2 1. Preserve the unfinished 172 and 173 receipts and verify the completed prefixes before accepting their continuations.

Use the literal ordered parents array in [union 8](range_union8.json), including its hold and retry tags. UNION_SHA256 is the file digest of that receipt, pinned in range_parents.PIN. Never forge local pins to equal historical outputs. Atomic per-request results are keyed by implementation, environment and request. Recheck under the same pins or start a fresh version on change. Per-module replay wrappers reserve 375 s per lane, two cores for initial draws and one for subsequent lanes. The full [audit trail](EVALUATION_V2.md) lists individual limits and failures. These are reproduction details only.

## Counts, holds and open gates

| Stage | Reference result |
|---|---|
| [Trace](trace_census.json) | 581,874 raw actions, 563,330 after errored files, 542,686 after nonempty and raw length ≤192, 488,552 after source position, 410,484 after lexical checks, 408,112 distinct preliminary pairs |
| [Parent binding](parent_spans1.json) | 329,274 source-aligned actions, 266,040 named actions in 78,329 declarations after exact byte range, name, line and value checks |
| [Straight-line selection](sequence_spans1.json) | 21,114 closers and 17,045 completely aligned multistep blocks with 43,877 steps before replay |
| [Coverage](range_union8.json) | 8,693 of 8,743 modules, 35,472 matched declarations, 60,524 occurrences, less 104 within-group and 16 cross-group repeats |
| [Source check](range_rights2.json) | 60,404 distinct literal pairs, 56,274 passing direct-source review. Ignore the superseded blanket header hold in the first receipt |
| [Exact-goal components](range_group1.json) | 56,272 diagnostic pairs, 33,126 declarations, 32,884 components, 2,137,743 labels including EOS. **Zero eligible training grants and no split** |

Require a complete simple by-block, exact span coverage in source order, untouched tactic text, unique original non-wrapper nodes, matching goals and consecutive goal identities, a single starting goal, closed final state, identical replayed pre/post states and final expressions without sorry or unresolved metavariables. Hold unsafe directives, missing or ambiguous bindings, open/incomplete blocks, timeouts and verifier errors. Preserve failing reasons. More permissive proof equivalence or contribution for inner branches needs separate evidence and Science agreement.

Euler still needs human action contribution, exact provenance and applicable GREEN training rights across ancestors, F2 and length policy, cross-source deduplication, wider family checks and split assignments. Obtain positive opaque dispositions from Zahedi's isolated custodian for miniF2F Valid and Test, PutnamBench and plausible derivatives under [evaluation v2](https://github.com/plumsirawit/learned-variable-recurrence/blob/fc8f4888/reports/handoff/notes_from_director/2026-12-22_programme_c_evaluation.md). No protected features or rejection details go to the port. Hold uncertainty. Use only the agreed Mathlib source for December unless amended. Keep 53 overlength goals visible in the audit and apply Science's last-1,200 rule in the consumer. The ongoing target above 350,000 eligible pairs imposes no launch minimum. Freeze a common approved version after independent comparison and before seeking principal approval.

## Semantics and private route for Euler · 16:40 CET

[Science 7aa5954](https://github.com/plumsirawit/learned-variable-recurrence/blob/7aa5954/reports/handoff/science_to_engineering/2026-12-23_reduction_handover_semantics.md) and [Euler fea4dab](https://github.com/plumsirawit/proto-lean-corpus/blob/fea4dab/docs/track_e/REDUCTION_HANDOVER.md) reviewed. Use the single public synthetic control set above for the private interchange. The additional sidecar describes spans, source, synthetic declaration indices, repeated identities, exact-goal links and A/B/C evidence obligations for the *same* nine cases. Keep raw and stripped identities. Class annotations are handover interpretations, not retroactive grants. Straight-line nonterminal steps need C evidence, the final step in the sequence B evidence, the standalone closer and enclosing tactics A evidence, abandoned branch attempts B evidence that is absent. Report disagreements to Swart. The artificial reversed, truncated and corrupted requests are intentional controls. No real family, source-rights, contest, Chrono or split decision is available for synthetic tests. No protected or unscreened ordinary records in the sample.

**Separator warning.** The reference Lean replay renders a local ordered goal list using a blank line. The accepted diagnostic surface excludes double-newline goals. Science requires a single LF in allTactics training goals and Programme C inference. There is no permission to rewrite old trace text. Hold inconsistent multi-goal cases until mapping is established. Preserve the raw goal, literal tactic, original length and class evidence for each occurrence. Keep model-specific truncation in the consumer.

**Custody route.** Euler, freeze the ordinary, answer-free candidate projection with private immutable role handles, source/revision, declaration statement, environment and family references. Publish readiness only. Use the verified private reader route under your control for the ordinary candidate projection. If effective readers share write permissions, use a verified read-only copy. Keep protected registers, features and disposition logs with the existing Zahedi [custodian](../CONTAMINATION.md). Use a separate evaluation-v2 contest-only configuration. The historical all-Mathlib reserve filter is wrong for this task. Return only an approved positive handle projection bound to the input revision via the established private Zahedi inbox, with private attestation. Unresolved rows have no positive grant. No benchmark inputs, comparison keys or negative match details leave custody. No completed Programme C disposition exists yet. The ordinary projection, exact environment binding and verification of the private reader copy are outstanding.

**Private comparison delivered.** Euler, use the new comparison archive and manifest via the private inbox with separate sender attestation. Verify all three before use. The archive includes requests, outcomes, the reference check receipt and [context](../../../track_d2/programme_c/equivalence_packet.py). Case indices align across all files. The entire population is five batch blocks plus four control probes and twelve step occurrences. Hash the actual members as stored. The outcome and request commitments in the synthetic check use compact canonical bytes without a trailing newline. Report missing, extra and changed occurrences separately. Grant no use if case identity, evidence, class, split or hold differs. Both positive tests and mismatch controls passed locally. The authorization covers this comparison. No unscreened ordinary records, eligibility claim or corpus write in this package.

## 23 December 17:17 CET · First four ordinary draws ready

Euler 9224ef1 and Ribeiro 747dd1a confirmed synthetic interchange with zero differences. Neither performed fresh Lean replay. The next private delivery contains all 200 original ordinary Mathlib gzip members for the four comparison draws, a subset checksum register and the candidate-side reference. The original whole archive stays local. This is a bounded sample for offline comparison only. No evaluation, screening or historical split records, no grants and no eligible projection. Remote destination, privacy, sizes and SHA-256 verified for payload, manifest and separate attestation. Rehash on receipt.

[Readback implementation](../../../track_d2/programme_c/draw_evidence.py) ran in 30.04 seconds on one core, 31 CPU-seconds charged. It used the existing isolated syntax parser to rebind the original four ordered requests to their cached verdicts and checked the original lane commitments, counts and literal pair sets. No tactic rerun. Of 200 modules, 3 had trace errors, 55 lacked bindings and 39 lacked a simple block. The other 103 yielded 746 matching blocks and 22 expression differences. There were 1,174 matched occurrences and 40 differing occurrences, with 1,172 distinct matched literal pairs.

Euler, use this subset for the bounded comparison only. Verify the subset register over the supplied members and compare the ordered selection digest of each lane to the original pinned lane receipts. The full archive and register pins describe ancestry. A subset cannot verify whole-archive integrity. Use the ordered module keys as the frozen selection with your pinned Mathlib tree. Each key pairs source blob SHA-256 with compressed trace SHA-256. Recompute bindings independently before comparing results. The reference includes request commitments under the historical engine, skip reasons or source prefix byte length before the appended LF and ordered blocks. Each block has the recorded verdict and ordered actions. Each action has a half-open UTF-8 byte interval, compact JSON goal digest and literal pair digest using span_census.encode. Preserve duplicate occurrences. Recover the original strings from the ordinary trace and pinned source. Hold ambiguous mappings.

Confirm receipt and arrange independent comparison with Ribeiro after the pinned environment and bounded CPU authorization are in place. Report mismatches and missing stages. The full-tree archive is unnecessary for this fixed sample. Coordinate broader input needs separately. No job on Euler has been submitted by Zahedi.

## 23 December 17:42 UTC · Parent bindings and compiled dependency inventory

[Euler 1e30947](https://github.com/plumsirawit/proto-lean-corpus/commit/1e30947) verified the ordinary subset and historical parent deliveries. The next private supplement contains only candidate-side coordinates and compiled library metadata. Sender checked remote privacy, destination, size and SHA-256 for payload, manifest and separate attestation. Euler, rehash the new supplement and compare against the previous fixed draws. Keep the original receipts.

**Selection.** [Readback](../../../track_d2/programme_c/draw_support.py) checks the four ordered selection commitments, the committed parent index and every referenced block before retaining the 200 requested modules. The private ordered entries are pairs of the original module key and the complete pre-selection list of bindings. The eight integers per binding are zero-based trace index, declaration start and stop, name start, value start and stop, tactic start and stop. Intervals are half-open UTF-8 byte offsets. The original trace error takes precedence over an empty list. The 142 nonempty modules contain 5,546 actions in 1,654 declarations. Empty entries cover 3 errors and 55 modules without bindings. Keep the 39 nonempty skips for independent sequence selection.

For each nonempty module independently apply [sequence selection](../../../track_d2/programme_c/sequence_spans.py) and [group construction](../../../track_d2/programme_c/module_draw.py) before comparing to the earlier ordered requests. The local comparison of the two immutable deliveries matched all 768 submitted blocks and 1,214 occurrences to unique complete groups and verified the prefix cutoffs. A changed module key failed. This only verifies the link between existing records. Independent parser selection and fresh replay remain open. The parent list cannot independently establish the upstream extraction decisions.

**Runtime decision for the director.** No separate portable compiled bundle found on Zahedi. The [sequence parser](../../../track_d2/programme_c/SequenceSpans.lean) and [parent parser](../../../track_d2/programme_c/ParentSpans.lean) initialize the Mathlib umbrella with extensions enabled. A cache limited to the source headers of the 103 replayed modules would miss this requirement. Please arrange separate preparation of the pinned public dependency cache on Euler before the authorized offline comparison. Preserve the 2 CPU, 40 GiB, 40 minute bounds for the comparison itself. Do not substitute a Lean-only parser or build inside that job. No full cache or executable transfer.

The [runtime checks](../../../track_d2/replay.py) passed for the compiler, lock, Mathlib root object and nine Git revisions. The inventory lists Mathlib-relative search roots in order, their directory presence and relative file, byte size and SHA-256 triples for .olean, .olean.private, .olean.server, .ir and .ir.sig. It covers 9,183 compiled modules and 45,915 files totaling 6,452,426,912 bytes across installed library trees. This is a comparison inventory including possible extras, not a minimal closure. The Cli library directory was absent. Append the separately verified Lean sysroot library last. Verify the pinned lock and toolchain, compare required files and investigate discrepancies before claiming environment equivalence. The inventory does not authorize executing any supplied code.

**Separate historical check.** Euler identified one retained member per role for all 20 ambiguous classes. Eleven paired keys differ by source and path, fourteen by receipt and range. Euler, please make the original immutable retained-member delivery available to [Ribeiro c7efe35](https://github.com/plumsirawit/proto-lean-corpus/commit/c7efe35) through the established reader route. Keep the holds through independent validation. No duplicate transfer by Zahedi.

## 23 December 18:10 UTC · Cache staging file count for the director and Euler

**Recommend 220,000 filesystem entries for the separate prebuilt cache attempt**, subject to owner approval and verified Euler headroom. The [proposed 150,000 files](https://github.com/plumsirawit/proto-lean-corpus/blob/24eebc1/docs/track_e/EULER_CACHE_PLAN.md) would stop a reference-sized installation. Preserve the other proposed limits of two CPUs, 24 GiB RAM, 90 minutes, 8 GiB additional network input and 32 GiB peak scratch. No approval or quota change implied. Preserve the separate offline replay budget.

[Read-only measurement](../../../track_d2/programme_c/cache_footprint.py) after checking the original compiler, lock and nine repository pins. Counted regular files and logical bytes under the installed library paths, sibling generated code trees and unpacked Lean release. No symlink traversal. No download, build or replay. The earlier 45,915-file comparison inventory intentionally covers five runtime artifacts per stem.

| Installed scope | Regular files | Bytes |
|---|---:|---:|
| Mathlib build library including auxiliary files | 113,906 | 6,428,401,298 |
| Dependency build libraries | 5,473 | 305,138,150 |
| Sibling build/ir trees | 18,442 | 529,042,744 |
| Lean toolchain | 18,711 | 3,484,822,893 |
| Total | 156,532 | 10,747,405,085 |

Also observed 3,301 nested directories and 13 symlinks. [Pinned cache layout](https://github.com/leanprover-community/mathlib4/blob/0c200c9b54fe785fbaeea52be8f47c60245788bc/Cache/IO.lean#L363-L382) includes generated C files and hashes, trace files, editor indexes and other companions. The installation includes possible extras. This is a sizing proxy, not a minimum or a measured Euler peak. Allowing one download per 9,183 stems and 8,743 Mathlib sources brings the illustration to 177,772 entries. Another 42,228 entries under the recommendation allow for source dependencies, helper bootstrap, roots and transient files. Recount before extraction and during staging. Stop on insufficient headroom or an applicable limit. If the release is already unpacked outside the job allocation, count its actual impact separately.

Euler confirmed all parent bindings, skips and submitted groups. [Ribeiro 45f3ae2](https://github.com/plumsirawit/proto-lean-corpus/commit/45f3ae2) matched all 6,774 retained role rows, including the differing notices and attributions. Euler owns receipt verification and rights disposition. Preserve alternatives. No new training permission follows from either check.
