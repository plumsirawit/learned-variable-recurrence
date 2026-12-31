**23 December · Read-only consumer.** The [director decision a24f22d](https://github.com/plumsirawit/learned-variable-recurrence/blob/a24f22dab4f566f56755bcda3db3b20c0f7c6dccb06aea4f2c26df600ee50116/reports/handoff/notes_from_director/2026-12-23_formalmath_ownership.md) replaces the ownership model below. [Euler](https://github.com/plumsirawit/proto-lean-corpus/blob/lvr-formalmath-euler/docs/track_e/STATUS.md) owns all shared writes, corpus admissions and releases of private versions. Zahedi maintains local experiment derivatives and reports evidence separately. See the [current roadmap](ROADMAP.md).

## Owner amendment · 21 December 2026 05:31 UTC · Effective immediately

F2 governs every student-visible byte, even masked prompts, tool feedback and retrieval. Accept eligible formal Lean and structured controls only. Exclude prose, comments, explanatory traces, informal statements, diagnostics and free-text instructions. Offline reasoning may use existing permitted tools. AI-assisted source, attributed code, model-generated proofs, autoformalization and verified synthetic mathematics are permitted in principle. Do not require exclusive human authorship, a special AI opt-in for otherwise eligible grants or older source dates. Stop investigations whose sole purpose is excluding AI involvement. Retain known credits and actual source and teacher terms. Apply the GREEN release policy per upstream, objective and ancestor. Preserve notices, transformations and prior withdrawals. No release, training, protected access or new agents under this amendment. Distinguish source rights, F2 rendering, verifier compatibility, contamination review and launch authority. Earlier conflicting instructions are historical.

# Track E · Formal mathematical data for LVR-Prover

**Decision of 21 December 2026 · Hypothesis B, representation F2**

Train a randomly initialized prover entirely on formal mathematics. The student takes a Lean declaration or proof state with its formal context and produces Lean tactics, proof segments or complete proof bodies. Lean checks the result. The engineering objective remains a competitive open-weight prover of roughly one billion parameters.

We adopt formal-only learning as a design constraint. We make no claim that it beats mixed training. Prose pretraining, mixed-data controls and anonymous symbol encodings are outside this cycle.

**Owner decision · Two repositories, two roles.** The owner will brief the operators separately. This document does not start an agent or reserve hardware. [Integration log](STATUS.md) · [Producer scope](https://github.com/plumsirawit/proto-lean-corpus/blob/track-e-ribeiro/docs/track_e/README.md) · [Exchange contract](https://github.com/plumsirawit/proto-lean-corpus/blob/track-e-ribeiro/docs/track_e/INTERFACE.md) · [D2 roadmap](https://github.com/plumsirawit/learned-variable-recurrence/blob/track-d2-zahedi/reports/track_d2/ROADMAP.md)

| Owner | Write scope | Deliverable |
|---|---|---|
| New Codex on `ribeiro` | `proto-lean-corpus` → `track-e-ribeiro` | Source acquisition, autoformalization, proof production, verification, versioned private batches and offers |
| Existing Codex on `zahedi` | This branch, `track-e-formal-data` | Loader, validation, integration tests, snapshot manifests, acknowledgments and supply requests |
| Same Codex on `zahedi` | `track-d2-zahedi` | Final F2 admission, tokenizer, student training, evaluation and resource accounting |

Euler's existing extraction session continues independently. Keep D0/D1 closed and Science C0 unchanged. No other agent inherits these write scopes. The producer handles new data acquisition. D2 can use existing approved inputs while the loader is under development.

## Student boundary

The rule covers tokenizer fitting, all weight updates, prompts, retrieved context, demonstrations, proof repair and model-visible feedback, including masked inputs. Apply it to evaluation prompts too. A hidden loss mask still allows attention to the prompt.

| Channel | Allowed | Excluded |
|---|---|---|
| Input | Formal Lean declarations, imports, definitions, hypotheses, goals, scoped premises and checked prior steps | Papers, English instructions, informal statements, docstrings, comments, explanatory strings and diagnostic prose |
| Target | Lean tactics, proof terms, complete proofs and delimited valid segments | Explanations, model reasoning traces, failed attempts presented as proofs, placeholders and truncated completions |
| Control | Fixed structural delimiters, formal state transitions, numeric rewards and enumerated outcomes | Natural-language templates, free-text errors, theorem descriptions and text copied from provenance |

Keep Lean keywords, notation and meaningful identifiers such as `Nat.add_comm`. F2 excludes prose. It preserves the mathematical vocabulary humans gave the library. It does not imply independence from human knowledge or from teacher assistance.

Use Lean-aware parsing to select declarations and remove comments and documentation while preserving token boundaries. Omit prose-bearing commands and quarantine ambiguous literals or unsupported syntax. Never edit the semantics of a theorem to make it fit. Reparse the rendered record, compare the original statement and replay proof targets in the pinned environment. Include tests for nested comments, documentation, strings containing comment markers, Unicode, quoted identifiers, printed goals, diagnostics and teacher wrappers.

## Configuration for the first handoff

```yaml
track: E
activation: owner_brief_received_zahedi
student:
  hypothesis: B
  representation: F2
  initialization: random
  natural_language_tokens_allowed: 0
  keep_lean_identifiers: true
  tokenizer_fit: eligible_formal_train_only
  tokenizer_candidate: byte_bpe
  context_candidates: [2048, 4096]
  mixed_or_prose_arms: false
production:
  use_existing_formalizers_only: true
  train_autoformalizer: false
  teacher_provenance_required: true
  pass_teacher_prose_to_student: false
  protected_splits: closed
  unknown_eligibility: quarantine
handoff:
  producer_branch: proto-lean-corpus/track-e-ribeiro
  integration_branch: learned-variable-recurrence/track-e-formal-data
  contract: track-e/v1
  consumer: D2
  corpus_version: pending
  release: private_pending_review
```

The token rule concerns the content of records. It does not ban byte sequences shared by English and Lean. A byte-level tokenizer must still round-trip every admitted Lean record.

## Data production priorities

| Order | Source | First decision |
|---|---|---|
| E0 | Inventory and provenance | Reuse the [proto-lean-corpus contract](https://github.com/plumsirawit/proto-lean-corpus/blob/427d89d2de790fbad7bdb7290aea5d2d3b920498/docs/contract.md). Identify unique eligible statements, usable bodies, environment versions and duplicate families before bulk work. |
| E1 | Existing formal mathematics | Start with eligible Lean files and traces. Audit OProofs and MathCorpus lean-source for new coverage alongside NuminaMath-LEAN, Lean Workbook, Goedel and Tau Ceti. Compare archived and upstream inputs. Record local port success separately from original-environment verification. |
| E2 | New proofs of existing formal statements | Use symbolic procedures and existing open-weight provers. Preserve distinct successful strategies and intermediate proof states. Freeze the statement before generation. |
| E3 | Procedural generation | Begin with proof-producing generators. Track proof structure and hold out generator families to detect template memorization. |
| E4 | Autoformalization | Build an incremental offline pipeline over eligible arXiv versions, textbooks and other authorized mathematics. Start with small, self-contained lemma sets and existing models. Compare meaning before crediting a translation. Scale after measuring yield, rights and cost. |
| E5 | Utility assessment with D2 | Compare formal sources at matched cost on fresh development families. Measure additional verified solves over the same symbolic control and losses on previously solved cases. |

Teachers may read prose offline. Only sanitized formal records cross into D2. Retain source, teacher, revision, decoding procedure, terms and verification history privately. Disclose teacher assistance. A checked proof establishes the generated Lean statement. Semantic fidelity to an informal original requires a separate review. Keep unreviewed translations quarantined. Reclassify a mismatch as synthetic only after an independent check of mathematical value, assumptions, provenance and eligibility.

## Admission and isolation

1. **Split first.** Group equivalent declarations, variants, proof descendants and generated families before fitting the tokenizer or retrieving examples. Audit import dependencies, exact and near duplicates and cross-source overlap. Use approved blind exclusion identifiers. Quarantine unresolved overlaps.
2. **Keep protected sets closed.** Follow the [exposure register](../science_v2/exposure_register.md). Exclude miniF2F-test, the 4,680 Mathlib test theorems, 501 Track C reserves, 516 unused D roots, PutnamBench and all other locked material. Keep previously exposed development sets exploratory.
3. **Separate evidence levels.** Screened formal source can support language modeling with its environment status recorded. Remove admissions and invalid fragments. Valid unproved statements can seed search. Proof supervision requires checked transitions or independently replayed complete proofs. A successful step is not a solved theorem.
4. **Check certificates.** Isolate untrusted Lean inputs. Pin imports, environment, statement and original prefix. Reject new axioms, admissions, self-reference and changed assumptions. Require an axiom audit and independent clean replay, including a fresh target name, for terminal credit. Treat timeouts and infrastructure errors as unresolved.
5. **Keep audit data separate.** Maintain the private problems, proofs and provenance tables. Export student examples by an explicit field allowlist. Keep raw text, model transcripts, archives, data, checkpoints, credentials and row-level evidence outside Git. Review source and teacher terms for training and release separately.

## Integration on zahedi

The [F2 reset](https://github.com/plumsirawit/learned-variable-recurrence/blob/track-d2-zahedi/reports/track_d2/STATUS.md) retires the previous vocabulary, packed shards, checkpoints, optimizer state and mixture forecasts. A later pre-reset rehearsal used prose. Preserve that history for audit only. Recheck eligible original Lean records, fit the tokenizer only on frozen formal training data and initialize fresh weights. There is no fixed 2–5B token minimum.

1. **Start independently.** Use separate worktrees for LVR E and D2. Develop the reusable loader and synthetic tests under `track_e/` here. Keep the D2 adapter and immutable input selection in the D2 worktree. D2 continues H–K within its existing limits even if no producer export exists.
2. **Coordinate.** At startup, each handoff or checkpoint and about hourly while active, fetch [producer status](https://github.com/plumsirawit/proto-lean-corpus/blob/track-e-ribeiro/docs/track_e/STATUS.md) read-only. Pin the reviewed producer commit and contract revision. Publish requested data kinds, version pins, blind exclusion needs, minimum useful coverage and incompatibilities in [STATUS.md](STATUS.md). No implicit scheduler or remote code execution.
3. **Validate.** Follow the [shared contract](https://github.com/plumsirawit/proto-lean-corpus/blob/track-e-ribeiro/docs/track_e/INTERFACE.md). Test first with a synthetic fixture, including rejection cases. Verify the private batch digest, shard sizes and hashes, schema and joins, allowed fields, family split and rights, environment compatibility, rendered identity and replay evidence. Apply D2's own F2 checks. Keep uncertain records out. Report counts for source modeling, proof supervision and search separately.
4. **Acknowledge.** Record batch ID, manifest hash, producer and loader commits, accepted and rejected counts by use, cost, failures and next request. A missing payload is `unavailable`, never an empty success. Request a new batch if contents change. Do not block on upstream work when a clean local task remains.
5. **Adopt reproducibly.** In D2 pin the reviewed loader version, source offer, contract, accepted manifest, split, renderer and tokenizer digests. Use a reviewed local package or equivalent pinned import. Never read a moving branch at train time. Make useful accepted data available for the next authorized snapshot. Do not silently change a frozen run, resume old weights on new token IDs, or refit a tokenizer in place. Test rollback to the last accepted snapshot.

## First joint milestone

Demonstrate the full handoff of a synthetic fixture, then one small private real-data pilot. A clean rebuild must yield identical eligibility decisions and example IDs. Corrupt, mismatched and prose-bearing examples must be rejected. Fixtures count for zero training supply. Report actual delivery and consumer acceptance separately. Do not publish private payloads.

Report unique theorem families, statements, verified proofs, strategies, state–action pairs, formal source tokens, supervised target tokens and repeated exposure separately. Measure CPU/GPU hours per new accepted theorem family and coverage beyond cheap automation. Multiple renderings of one proof count once for mathematical coverage.

Before any compute proposal apply the [research gate](../science_v2/research_gate.md). Specify mechanism, scale reversal risks, decision affected, cost and stopping conditions. E integration does not increase D2's compute allowance, authorize larger models, open protected evaluations or permit publication.
