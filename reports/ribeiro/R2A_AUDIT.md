# R2a · Transition audit before sampling

29 December 2026 · [Director disposition](https://github.com/plumsirawit/learned-variable-recurrence/blob/d2575ad3/reports/handoff/notes_from_director/2026-12-29_ribeiro_r1_r2_disposition.md).
One CPU-only feasibility audit on Ribeiro, at most 1,024 leaf occurrences
and 15 core-hours including setup. No GPU, model, training or search data.

## Sampling frame

Use the [v0.4 snapshot](https://huggingface.co/datasets/plumsirawit/LVR-FormalMath-v0.4/tree/462fc86c91cbda13000023d2bdb4488a1f81a96b)
and its pinned Mathlib `0c200c9b`. Check release object sizes and SHA-256.
Project file and split metadata only from row groups with minimum and
maximum split both train and no null split. Recheck historical membership
by the release path hash. Exclude each group's first and last file to
avoid partial spans at group boundaries. Require a file in both views.

This conservative frame has **699 files** in common, from 1,946 raw and
913 pairs interior files. No mixed row group supplies payload. This can
underrepresent long files. Estimates apply only to this restricted frame.
Do not infer a full-pool training volume from it.

Before any leaf draw, freeze the following deterministic two-stage sample.
Rank files by ascending SHA-256 of UTF-8 `20261229-R2a`, NUL, and the
repository-relative file name. Take the first 128 files, with no replacement
for empty strata. In each, join original raw spans to pair occurrences by
file and ordinal. Apply Pilot 1 `lp_views.py` at `6b92524b`, including
its step predicate and strict containment test. Keep leaves only, with
nonempty goal and tactic and at most 192 raw tactic characters.
Rank eligible occurrences by the same hash with one additional NUL and
the decimal ordinal appended. Take up to eight per file. Break hash ties
by file and then ordinal. Record file size n and inverse inclusion weight
(699/128) × n/min(8,n) for sampled occurrences. Report raw counts and
the ratio of weighted totals. Do not replace failures.

## Evidence and accounting

Use Lean v4.37.0-rc2 and REPL libraries `7cd717a` in read-only isolation.
Bind exact source, revision, span, syntax kind, ordinal and ordered
pre-state. Require successful independent cold file compilation and
reject a missing or incomplete enclosing proof. For a unique matching
tactic node, read goalsBefore in mctxBefore and goalsAfter in mctxAfter.
Use the environment immediately **before** the enclosing command for
replay. Reject a visible target. Replay the exact tactic text, requiring
the identical ordered post-state. Compare nested steps in their local
focus. Empty local post-state need not mean the whole theorem closed.

Report failed source or state bindings, unsupported or ambiguous nodes,
timeouts, replay errors and disagreements. Separate terminal and unchanged
states. Exclude unstable metavariables, contradictions for identical
rendered inputs, and context overflow (1,200 characters per state).
Collapse identical triples within a declaration. Report distinct states,
declarations and files. No neighboring-row substitution. Keep every
individual result and all source text private. Any unresolved provenance
or replay disagreement bars the affected labels from use. The audit
creates no admission or R2b authority.

Reserve at most 128 one-core file jobs of 240 seconds each, at most four
at a time. Charge the wall ceiling against one core for each, including
restarts within that job. Reserve up to two further core-hours for setup,
indexing, aggregation and tests. Stop before either limit or the end of
authorization. Respect V/N priority. Report any unrun denominator.
