## Effective 21 December 2026 · Recurring technical screening

The owner designated the existing zahedi operator as custodian and technical administrator. Automated preparation of answer-free representations, exact, structural, approximate and family screening, limited logged review of suspicious answer-free pairs, recurring batches and admission of eligible verified GREEN formal data to a new candidate are authorized. No independent appointment, per-batch owner signoff, one-run restriction, 3,431 cap or seven-day expiry applies. Keep reservation boundaries. Screening is isolated from training, retrieval, teachers and scoring. No protected data on Ribeiro, no benchmark answers or traces in model pipelines, no tuning against protected results, no new training or release. [Current handoff](https://github.com/plumsirawit/learned-variable-recurrence/blob/track-e-formal-data/reports/track_e/SCREENING.md). Earlier conflicting text and the v1 receipt are historical only.

# Private Track E consumer

Use a separate Linux CPython 3.12 environment with [pinned PyArrow](requirements.txt) on zahedi. Run `python -m unittest track_e.test_intake`. Keep the worktree clean. Use a new private directory per store and umask 077. Check local scratch capacity, ownership and access permissions. Never use shared home as the working store. No data in Git. Allow at most 50,000 rows and 64 MiB per file for this initial implementation. Keep the actual pilot much smaller.

Review the offer commit, contract digest, exact code commit and source revisions read-only. Create a separate private offer JSON with keys `batch_id kind sha256 producer_commit offer_commit contract_digest`, taking the SHA256 of the exact manifest bytes from the published offer. Do not derive it from a received manifest. Verify code ancestry against the reviewed producer branch. No remote code is loaded. Invoke from the clean pinned loader commit with

~~~bash
umask 077
python -m track_e "$STORE" "$BATCH" "$OFFER" --lean "$LEAN"
~~~

Only the [closed fixture profile](https://github.com/plumsirawit/proto-lean-corpus/blob/585049a/docs/track_e/WIRE.md) is enabled initially. Its fixed proof, fresh replay, proposition and transition checks use local synthetic literals only. All four outputs and every row must agree with the independently computed identities. No payload bytes are executable. Reject unknown schemas, extra fields, unsafe paths, invalid joins, rehashed mutations and stale evidence. Audit logs never enter the model. Treat fixture receipts as zero supply. A real profile requires independent positive membership, exact F2 rendering and replay, source-level GREEN review and a new versioned adapter before enabling intake.

The local lock serializes writers. The first offer binds the immutable ID to one manifest. Every file is checked before Parquet decoding. Private snapshots, evidence and policy bytes are content-addressed. Retry identical inputs after interruption. Partial temporary files cannot become receipts. Use `--parent "$HEAD"` only for the explicitly selected verified chain. No implicit latest pointer. Roll back by selecting a previous recorded digest, verify its entire chain and reprocess unaffected later offers. A replacement requires a new batch ID and a parent predating the retired batch. A failed or unavailable transfer supplies no new head. The D2 worktree must separately pin adoption. Check the current [acknowledgments](../reports/track_e/STATUS.md) and producer before each handoff.

## Positive-logic-v1 extension

[Pinned profile](https://github.com/plumsirawit/proto-lean-corpus/blob/58ca48f/docs/track_e/WIRE.md). **The one historical pilot is eligible for proof supervision under two exact parent and decision pairs.** Count the offer once. Its [current review](../reports/track_e/lineage.json) enables no other real profile. Supply additional offer key `rights_sha256`, retain the private detached rights sidecar beside the batch, and add `--review "$LOCAL_DECISION"` to the invocation above. Use a **separate** private store for real pilot batches. The independent D2 decision is generated from the positive training subset and local cold replays. Its exact digest is fixed in [logic.py](logic.py). A change to the producer, headers, reviewed ancestry, membership, proof, tactics, availability of evidence or release rights requires a new review. No fallback to accepting arbitrary records. E validates only the bytes of an independently reproduced local decision. Lean never runs incoming content.

Verify all five rights nodes, one original and three derived proof identities, file-specific grant, author, modifications, terms, exclusions and 18 checker results. The checked role is proof supervision only. No token fitting, retrieval, release or unrelated family is covered. The library build digest identifies the producer build. D2 separately checks the same toolchain, dependency revisions, fixed tasks and expected outputs. This does not prove bitwise equality of the two dependency builds.

Admission is separate from adoption. Preserve the detached sidecar, policy, source evidence, hashes and previous snapshot on every retry. Keep the exact loader revision in the receipt even when later documentation commits advance the branch. Historical code records the earlier decision only. Do not bypass the current withdrawal to reproduce a pilot. The [status](../reports/track_e/STATUS.md) records the actual decisions.

## Parent verification on recovery

Require a trusted external head digest. Before returning any selected parent, including on unavailable input or a repeated offer, validate the entire chain from its root. Check private regular files, owner, access, digest, schema, batch binding, manifest, exact shard bytes, review and offer. Reconstruct the decision with the current checks and require canonical byte equality. The stored loader revision is historical provenance. Selection of an approved loader and trusted head is still external. No automatic head discovery.

Withdrawal is enforced before opening any withdrawn real evidence. Preserve missing, damaged, superseded or revoked snapshots for investigation. Restore only verified immutable copies to a separate private store. Never advance from incomplete evidence or reuse an earlier loader to bypass a current hold. The implementation rereads all selected batches, which is suitable for bounded pilots. Measure the cumulative cost before long chains.

Run `python -m unittest track_e.test_intake track_e.test_subset_fixture` for the intake and synthetic subset checks. [subset_fixture.py](subset_fixture.py) simulates externally pinned decisions in a closed mock namespace. It never grants a use or reads protected material. No production interface is authorized by this rehearsal.

## Independent comparison return path

The [offline verifier](pilot_receipt.py) is separate from Parquet intake. Run `/usr/bin/python3 -m unittest track_e.test_pilot_receipt` in the zahedi system Python 3.12.3 environment with the distribution's cryptography 41.0.7. Keep the PyArrow-only environment unchanged. In an isolated environment containing both dependencies run the full suite with `python -m unittest discover -s track_e -t .`. Do not use these test keys, fixture handles or clocks for real decisions.

[Protocol and limitations](../reports/track_e/PILOT.md). No protected data reader, training allowlist or enabled wire profile. A verified signature supplies only evidence for subsequent review.

### Recurring screening metadata only

Run `python -m track_e.digest_offer ABSOLUTE_PRIVATE_FOLDER PUBLISHED_MANIFEST_SHA256` with the GitHub commitment from the reviewed producer revision. The private directory holds exactly the manifest and one gzip file. Verify the producer ancestry, source revisions, original staging and review evidence separately. The commitment returned for the sorted (handle, binding, family, role) tuples must join the D2 receipt. Partition large transfers into independent immutable batches before the 512 MiB decoded file bound. There is no student loader or admission path for this metadata. Retain the older one-off receipt only as historical synthetic evidence.

### Private evidence review

The five-cohort snapshot is pinned by [the register](../reports/track_e/screening2.json). The check uses local source files on zahedi. Verify the D2 host guard, STOP files, revision and runtime pins first. Build CheckStatement.lean using the pinned Lean compiler with C output and leanc -rdynamic -O2. The private executable checksum is fixed in evidence_join.py. Use an empty private destination for rebuilds and retain prior binaries. A changed build needs a new verified pin.

Run the evidence_join module with arguments for the private E store, candidate-only sidecar directory, pinned D2 runtime root and training frontier manifest. It expects evidence_a and evidence_b directories containing the corresponding immutable producer commitments, and private positive subsets in screening2. It emits aggregate counts. The worker receives candidate declarations only after positive subset selection and source byte verification. It runs without network or a writable training mount, parses command boundaries without executing the source and reads compiled theorem types. Draft joins do not create training records. Never concatenate this metadata with student data.

### Original proof profile

Use Python 3.12, PyArrow 20.0.0 and tokenizers 0.23.3 with the pinned D2 vocabulary for aggregate lengths only. Keep system Python extensions out of this environment. Use the D2 runtime and STOP preflight. From the consumer checkout compile Replay.lean with the pinned Lean compiler using `lean -c "$P/replay/replay.c" track_e/Replay.lean` and `leanc -rdynamic -O2 -o "$P/replay/replay" "$P/replay/replay.c"`. P denotes a fresh private consumer store. D denotes the reviewed D2 runtime root. Require the pinned executable hash before use. Populate the evidence, parser, rights and positive subset inputs from the immutable transfers. No producer scripts run here.

Run `python -m track_e.original "$D" "$P" proof_c` and repeat with proof_d. Each module runs offline with read-only dependencies and no student access. Only an authenticated original source prefix may reach the compiler. Use `python -m track_e.original_offer "$D" "$P" "$ACCEPTED" "$P/admit_b" "$VOCAB"` with the accepted candidate sidecars and the screened v7 vocabulary. Rebuild in a fresh destination and compare all files. Every directory is immutable. Recheck revocations before adoption. Rejected inventory lengths are aggregate accounting only. Only direct.jsonl may pass the D2 candidate boundary, under a pinned positive manifest. Generic pilot receipt rules remain unchanged. For span receipts problem and proof identity are verified by regeneration and exact table identity. Store the attribution graph and ancestry privately.

For preflight of the remaining drafts run `python -m track_e.draft_replay "$D" "$P" "$ACCEPTED" "$FRONTIER" "$FRESH" "$VOCAB"`. Only the authenticated training frontier may resolve a Mathlib source. Other reviewed sources are pinned Init, Std and Batteries modules. The script first joins all evidence and selected handles, then re-elaborates original module prefixes. It emits private verification IDs and aggregate inventory only. Run a second time with a fresh output directory and compare receipts. Repeat admission separately on the producer's eventual proof export. Never use a draft as a student parent.

For Range, StdMap and LongStd, verify the [follow-up commitments](followups.json). Store each delivery under original_LABEL. Run `python -m track_e.offer_replay "$D" "$P" "$LABEL" "$P/full_${LABEL}_a"` and repeat with suffix b. Run original_offer with the same arguments as Init, a fresh output named admit_LABEL_c and the lowercase label appended after the vocabulary. Repeat with suffix d. Compare all outputs including positive declarations and private rejection audit. This full reconstruction route deliberately excludes Mathlib Fields.

### Source projection and selective rows

Check source_pins.json and followups.json against the independently published offer before staging source_LABEL and original_LABEL. For LongMore use the same full reconstruction route as LongStd. For each non-Mathlib source run `python -m track_e.source_lm "$D" "$P" "$ACCEPTED" "$P/dense_${LABEL}_c" "$VOCAB" "$LABEL"` and repeat with suffix d. This requires the separate source grant through every node. It reproduces the original proof first, then independently checks the new source files. No prefix or target is appended to a source declaration.

For Fields, use `python -m track_e.selective "$D" "$P" "$ACCEPTED" "$FRONTIER" c "$VOCAB"` and repeat with d. Authenticate both commitment arrays. Use only positive handles, the pinned training frontier, expected source revision, rights, exact hashes and duplicate proof replay receipts. No fallback to full module reconstruction outside the frontier. Compare all rebuilt files before publishing the next private manifest. Unresolved or missing parents stay excluded.

### Mathlib domain drafts

Use the pinned D2 interpreter with E's PyArrow dependencies on the module path, after the host, runtime, STOP and budget checks. From this worktree run `python -m track_e.domain_replay BASE PRIVATE ACCEPTED FRONTIER VOCAB DEST` on at most eight CPU cores with no GPUs. BASE and PRIVATE are the existing D2 and E private roots. ACCEPTED contains only candidate-side digests. FRONTIER is the original pinned training assignment manifest and VOCAB is the screened v7 tokenizer. Use independent fresh destinations, evidence_g and evidence_h, and screening2 additional9 through additional14 in register order. Compare receipt, ID, inventory and filter hashes. If counting fails after Lean, the same destination resumes only from the exact recorded replay and ID digests. Keep grants separate. No student input is produced.

### Selective domain grants

Use the same guarded environment and authenticated training frontier as for the domain drafts. Verify the published producer selection and crosswalk commitments, then match the private manifests, rights, parser and detached row arrays to the pins in followups.json and source_pins.json. For each nonempty screening5 label run the Fields command with that label appended after the vocabulary, once per fresh suffix c and d. Only the exact previously replayed IDs may resolve original source bytes. Run `python -m track_e.domain_decisions "$P"` to reconcile both copies and compare all ten decisions to the lineage register before a D2 freeze. Preserve the prior empty selection and the original screening-only decision.
