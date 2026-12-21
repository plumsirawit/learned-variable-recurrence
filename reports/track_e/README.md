# Track E · Formal mathematical data for LVR-Prover

**Decision of 21 December 2026 · Hypothesis B, representation F2**

Train a randomly initialized prover entirely on formal mathematics. The student takes a Lean declaration or proof state with its formal context and produces Lean tactics, proof segments or complete proof bodies. Lean checks the result. The engineering objective remains a competitive open-weight prover of roughly one billion parameters.

We adopt formal-only learning as a design constraint. We make no claim that it beats mixed training. Prose pretraining, mixed-data controls and anonymous symbol encodings are outside this cycle.

**Status · Planning only.** No Track E agent, compute allocation, data acquisition, external calls, training or release is authorized by this document. Starting E requires a separate owner decision. D2 can prepare its F2 pipeline independently under its own authorization. Keep D0/D1 closed and leave Science C0 unchanged.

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
status: plan_only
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
  consumer: D2
  corpus_version: pending
  release: private_pending_review
```

The token rule concerns the content of records. It does not ban byte sequences shared by English and Lean. A byte-level tokenizer must still round-trip every admitted Lean record.

## Data production priorities

| Order | Source | First decision |
|---|---|---|
| E0 | Inventory and provenance | Reuse the [proto-lean-corpus contract](https://github.com/plumsirawit/proto-lean-corpus/blob/427d89d2de790fbad7bdb7290aea5d2d3b920498/docs/contract.md). Identify unique eligible statements, usable bodies, environment versions and duplicate families before bulk work. |
| E1 | Existing formal mathematics | Start with eligible Mathlib files and traces. Inspect NuminaMath-LEAN, Lean Workbook, Goedel and Tau Ceti by source. Compare archived and upstream inputs. Record local port success separately from original-environment verification. |
| E2 | New proofs of existing formal statements | Use symbolic procedures and existing open-weight provers. Preserve distinct successful strategies and intermediate proof states. Freeze the statement before generation. |
| E3 | Procedural generation | Begin with proof-producing generators. Track proof structure and hold out generator families to detect template memorization. |
| E4 | Selective autoformalization | Only if separately authorized, use existing models or coding agents to translate eligible external mathematics offline. Prefer self-contained lemmas supported by Mathlib. No whole-archive conversion or new autoformalizer training is assumed. |
| E5 | Utility assessment with D2 | Compare formal sources at matched cost on fresh development families. Measure additional verified solves over the same symbolic control and losses on previously solved cases. |

Teachers may read prose offline. Only sanitized formal records cross into D2. Retain source, teacher, revision, decoding procedure, terms and verification history privately. Disclose teacher assistance. A checked proof establishes the generated Lean statement. Semantic fidelity to an informal original requires a separate review. Keep unreviewed translations quarantined. Reclassify a mismatch as synthetic only after an independent check of mathematical value, assumptions, provenance and eligibility.

## Admission and isolation

1. **Split first.** Group equivalent declarations, variants, proof descendants and generated families before fitting the tokenizer or retrieving examples. Audit import dependencies, exact and near duplicates and cross-source overlap. Use approved blind exclusion identifiers. Quarantine unresolved overlaps.
2. **Keep protected sets closed.** Follow the [exposure register](../science_v2/exposure_register.md). Exclude miniF2F-test, the 4,680 Mathlib test theorems, 501 Track C reserves, 516 unused D roots, PutnamBench and all other locked material. Keep previously exposed development sets exploratory.
3. **Separate evidence levels.** Screened formal source can support language modeling with its environment status recorded. Remove admissions and invalid fragments. Valid unproved statements can seed search. Proof supervision requires checked transitions or independently replayed complete proofs. A successful step is not a solved theorem.
4. **Check certificates.** Isolate untrusted Lean inputs. Pin imports, environment, statement and original prefix. Reject new axioms, admissions, self-reference and changed assumptions. Require an axiom audit and independent clean replay, including a fresh target name, for terminal credit. Treat timeouts and infrastructure errors as unresolved.
5. **Keep audit data separate.** Maintain the private problems, proofs and provenance tables. Export student examples by an explicit field allowlist. Keep raw text, model transcripts, archives, data, checkpoints, credentials and row-level evidence outside Git. Review source and teacher terms for training and release separately.

## D2 reset and handoff

At [D2 revision 54ceb99](https://github.com/plumsirawit/learned-variable-recurrence/blob/track-d2-zahedi/reports/track_d2/DATA.md), a prose sample influenced the tokenizer. The report records zero paper gradient exposure. The old tokenizer, token IDs, packed shards, checkpoints, optimizer states and mixture forecasts are historical. Preserve them for audit. Reuse tested infrastructure and eligible source records after screening.

D2 should rebuild its vocabulary from the frozen formal training partition, initialize fresh weights, retokenize all data and remeasure costs. The previous 14.82M library tokens and 242,041 state–action examples describe overlapping views under an earlier pipeline. Count the new inventory before fixing the training budget. If supply is short, report the gap, repeats and a smaller feasible schedule. Never fill a deficit with prose.

**First deliverable after activation** · A versioned private pilot from existing Lean sources, a reproducible loader and an aggregate report that D2 can audit before any expansion. Supply the manifest digest, lineage and split IDs, environment pins, eligibility decisions, tokenizer training inputs by digest, replay receipts and rejection counts. D2 owns final tokenizer fitting and all student training.

Report unique theorem families, statements, verified proofs, proof strategies, state–action pairs, formal source tokens, supervised target tokens and repeated exposure separately. Measure CPU/GPU hours per new verified theorem and the fraction covered by cheap automation. Multiple renderings of one proof count once for mathematical coverage.

Before any compute proposal, apply the [research gate](../science_v2/research_gate.md). Specify the mechanism, reasons the result might reverse at scale, decision affected, budget and stopping rules. Pause promotion on leakage, false proof credit or unresolved rights. Expand only when a source adds useful coverage at a measured cost. No fixed token quota overrides these checks.
