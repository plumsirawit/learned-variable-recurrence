# How many statements might need review?

**Training-only rehearsal.** All declarations were already assigned to training. No protected statement, answer, fingerprint, benchmark reader, new family, external query or release decision. [Access still required](../CONTAMINATION.md) · [Results](calibration.json) · [Statement extraction](SYNTAX.md)

## Retrieval load

From 47,963 previous assignments, 47,960 had complete syntax coverage and 47,935 distinct structural type keys. Use the [fixed split and lookup](../../../track_d2/screen_calibrate.py) to place one representative of every repeated structural type into the 5,000-reference index first. Fill the remainder in deterministic type-hash order. Use the next 5,000 different types as queries. The 25 extra same-type controls are disjoint from the 5,000 ordinary queries. All numbers here are conditional on this construction, shared source library and compiler version.

| Review channel | Flagged queries out of 5,000 | Pairs |
|---|---:|---:|
| Five-token Jaccard ≥ 0.70 | 29 | 30 |
| Five-token containment ≥ 0.90 | 12 | 12 |
| Typed subtree Jaccard ≥ 0.75 | 188 | 211 |
| Typed subtree containment ≥ 0.90 | 261 | 348 |
| Either Jaccard | 205 | 229 |
| Union of all four channels | 302 | 394 |

The union referred **6.04%** of queries, with at most 14 matches per query. No full literal token matches across the two different-type cohorts. The posting lists returned precisely the same pairs and triggers as exhaustive set comparisons for a separately hashed sample of 100 queries plus all 25 repeat controls. Index and reconciliation took 99.11 elapsed seconds with 99.07 CPU seconds after the full structural and syntax pass of 551.47 seconds on ten workers. The second pass also rechecked inputs and reread the full private evidence. Costs are measurements of this implementation and cohort only.

**Exact control result.** The whole-type comparison identified 25 of 25 repeats by construction. Typed subtree similarity also referred all 25 and five-token similarity referred six. Literal statement equality alone found zero. The control population was selected by structural agreement. It is not an independent test of recall, proof transfer, semantic equivalence or benchmark contamination.

**Normalization.** Use source-aligned Lean syntax leaves after the declaration name, Unicode NFC and token boundaries. This literal channel retains binder spellings. Structural expression serialization normalizes bound and universe names by position, retains binder visibility, constants, literals, argument order and universe arity, and removes metadata. Compare unique rooted subtrees of 3–32 expression nodes and unique five-token shingles, or the full literal for shorter statements. Use intersection over union for Jaccard and intersection over the smaller cardinality for containment. Include all postings. A shared short expression can yield high containment. Unknown syntax stays unresolved. No blind text substitution or external digest lookup.

## Qualitative review

The [sample](sample12.json) was fixed after computing the main counts but before looking at the statement pairs. Order the 302 referred queries by the precommitted hash and take the first 12. Take the lowest-hash matching reference under the same rule. See [method](../../../track_d2/screen_sample.py). I reviewed the formal statements only. These are provisional routing judgments requiring context and provenance before any real exclusion.

| Sample positions | Routing | Reason |
|---|---|---|
| 1, 2, 6, 7, 9, 11 | Check for a common family | Inverse action, order duality, inverse maps, row versus column, specialization or equivalent rearrangement |
| 3 | Check exact assumptions and dependencies | Same integral conclusion with materially different regularity conditions |
| 4, 5, 8, 10, 12 | Ordinary similarity on this evidence | Shared constants, order notation or nearby mathematical topic without a matching task |

All twelve triggered the typed channel. A pair with the same numerical constant and unrelated conclusions illustrates a containment false alarm. A pair concerning row and column expansions illustrates a close dual requiring family review. None alone proves direct leakage. Counts from this sample are not error-rate estimates. Keep all provisional triggers for referral. Record a separate representative sample of screen-negative families under the proposed custodian protocol. No automatic rejection for a numerical threshold.

## Reproduction

Run the pinned syntax audit first, then `python -m track_d2.screen_calibrate`. Use `python -m track_d2.screen_sample` once per empty private sample destination. Compare aggregate hashes, exhaustive agreement and scope. This rehearsal has no production custodian, protected key store, cross-version mapping or authenticated subset path.
