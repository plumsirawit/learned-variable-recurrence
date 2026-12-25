# FormalMath · Admit validated binder renamings and verify tactic contribution

**25 December 2026 · Sirawit authorizes Euler to admit privately into two disjoint subsets, `exact` and `alpha_verified`.** This supersedes the exact-only restriction in the [optimization order](2026-12-25_formalmath_optimization_window.md) only for the validated case below. Euler owns implementation and automatic activation once the checks pass. Ribeiro audits asynchronously. No further routine approval is needed.

**Keep the armed 13:04 Zurich (12:04 UTC) production restart.** End optimization at cutoff and resume Mathlib recovery and external processing on schedule. If the new checks are incomplete, continue processing on the known-good strict path. Hold affected admissions until their required checks pass. Finish this admission validation alongside ordinary processing without delaying either queue or extending performance experiments. The verifier speed comparison remains a separate decision.

## Classify only after all required checks

- `exact` requires the existing exact proof comparison. Always try this first.
- `alpha_verified` requires a failed exact proof comparison explained **entirely** by renaming bound variables in the closed proof term. Compare the two original checked terms structurally, permitting differences only in binder-name fields of lambda, forall and let nodes. Require identical binding structure, bound-variable indices and scope, binder annotations, domains, values, universes, constants, metadata, projections and all other fields. Reject capture, changed references, open terms and unresolved metavariables. Retain both originals and a reproducible difference record. Never rename or rewrite the displayed training pair.
- Keep the declaration statement and type exact, with the original source span, tactic bytes, pinned environment, ordered goals and transitions, complete continuation and kernel-checked replay. A common proposition, proof irrelevance or general definitional equality cannot substitute for this comparison. No name erasure in source, premises, free variables or goals.

## Check contribution independently for every action in both subsets

Apply [Ribeiro’s controls](https://github.com/plumsirawit/proto-lean-corpus/blob/21357e7593568353430736b2c9a4179b9bccca6e/docs/track_e/STATUS.md#L5842-L5870) separately from proof comparison.

1. Trace the recorded step’s assignment through instantiated metavariables into the retained proof root. Require positive evidence that its result is consumed. A successful theorem, identical final term or changed state alone gives no contribution credit.
2. Replay from the identical prefix with only that step replaced by a no-op and the same continuation. Hold redundant actions that reproduce the same proof up to permitted renaming and the same ordered state. A failed continuation alone cannot prove use. Hold ambiguous, state-only, incomplete or inconclusive evidence. Bind both checks to the original step and replay receipts.

Preserve direct references, complete ancestry, role separation, axiom checks, family and split closure, contribution, encoding, screening, rights, validity and authenticated reload. For same-command references require proven prior kernel acceptance and exact identity or a verified inductive block under the existing rules. Leave unresolved cases held. No new exception for dependencies.

## Validate before activation

Pin the comparator, independent contribution checker, policy and fixtures. Reproduce the strict comparison on known exact controls. Require agreement with an independent check of permitted differences on a disjoint held-out set. Test nested renaming and a consumed intermediate lemma. Reject capture, switched same-type hypotheses, changed constants, binder annotations or metadata, substituted proofs, unused tactics and locals, reordered goals and missing ancestry. Demonstrate that contribution failures are caught even on exact matches. Require all controls to pass, zero unexplained disagreements, deterministic classifications, clean isolated replay and an authenticated combined reader round trip with correct counts before activation. Preserve any prior evidence. Recheck diagnostic candidates from original inputs through the full path. No automatic promotion of past results.

Version the private manifest and bind each decision to its evidence, policy and subset. Retain occurrence lineage. Deduplicate globally on the existing ordered pair identity across both subsets and sources. Prefer a fully passing exact occurrence when both qualify, subject to all inherited holds. Count the union once. Relabeling never earns growth. Preserve historical snapshots and revalidate before assigning either new label. On drift quarantine affected rows, suspend the affected path and fall back to validated processing.

Report validation status, controls, subset counts, overlaps removed, unresolved holds, net private change and net eligible growth separately. Include readiness and actual restart status in the scheduled update. Keep the [existing growth metric](2026-12-25_formalmath_eligible_growth.md), all STOPs, isolation, resource limits, renewals and reporting permissions. No training, scoring, redistribution or dataset release is authorized here.
