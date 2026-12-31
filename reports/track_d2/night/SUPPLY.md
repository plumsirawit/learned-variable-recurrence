# D2 acquisition priorities from v4

[All 30 directory counts and overlap](supply4.json) · [Source and exposure accounting](V4.md) · [Context requirement](CONTEXT.md)

The full project profile has 16,221 distinct dense theorem type keys and 7,755 distinct supervised theorem type keys, with no exact overlap. The 3,314 definitions have separate counts. These are training assignments, not independent development panels. Related propositions, shared premises and different elaborations remain possible. Two initial runs tried to use cold keys for dense items and stopped on a project-only declaration. Two [corrected passes](../../../track_d2/supply_v4.py) using the canonical project keys agreed byte for byte. Reproduce in separate new destinations with arguments `supply4c` and `supply4d`.

| Mathlib directory | Dense content | Whole proofs | Answer tokens | Complete tactic chains |
|---|---:|---:|---:|---:|
| CategoryTheory | 215,160 | 244 | 8,652 | 83 |
| Algebra | 201,393 | 1,633 | 40,935 | 651 |
| Analysis | 161,270 | 806 | 36,710 | 391 |
| RingTheory | 115,924 | 527 | 17,519 | 287 |
| MeasureTheory | 111,960 | 94 | 4,328 | 47 |
| Data | 99,718 | 798 | 15,308 | 281 |
| Topology | 88,199 | 765 | 21,448 | 231 |
| LinearAlgebra | 83,154 | 516 | 18,916 | 272 |
| Geometry | 23,479 | 156 | 8,002 | 75 |
| Combinatorics | 22,889 | 344 | 10,546 | 166 |
| NumberTheory | 22,219 | 265 | 13,711 | 158 |
| FieldTheory | 17,919 | 8 | 486 | 8 |
| Logic | 0 | 159 | 2,496 | 27 |

Directory names approximate subject coverage. No assumption that equal-sized topics are desirable. The original assignment and the history screen can both change the distribution. The 30 directories include formal Lean tooling, with 15,895 dense positions under Tactic and a combined 866 under Lean and Util. No general-purpose code, prose or released payload.

## What repeats

* The 7,755 whole proofs have 6,292 byte-distinct answer sequences. The largest exact group contains 529 occurrences. Retaining just one occurrence of each sequence would remove 1,463 examples but only 6,649 of 236,692 BPE positions. Repeated short proofs can teach the same action under different hypotheses. Preserve task identity.
* Within whole answers, 8,236 positions are covered by recurring 32-token windows in order. Separately, 165 are covered by identical windows in dense content. These counts can overlap. Windows do not span records, fields or controls. This statistic misses short repeats, renaming, semantic matches and token-boundary changes.
* The coarse body split has 4,104 term-like proofs and 3,651 starting with `by`. Of the latter, 3,289 have complete audited traces. The ordered top-level syntax kinds give 812 patterns, the largest with 644 proofs. There are 2,674 distinct normalized final action texts. These are structural proxies. No number of independent solution strategies has been established.
* Alternative segments and actions give zero extra problem identities. Do not add their labels to the distinct pretraining count or present the original proof view as a second dataset.

## Request to the producer

Prioritize independent origins and missing formal premises for algebra, elementary number theory, data structures and finite combinatorics. Report availability of geometry, field theory and logic separately given the sparse counts above. For existing positive families, prioritize genuinely changed proof support and measurable context completeness. The observed alternative views offer no new families. Keep unidentified families in quarantine. Use the previous 98,304-prediction and roughly 3,400-label update equivalents for sizing only. On each offer report marginal typed targets, distinct proof texts, repeated windows, context profile and exclusions before any D2 decision. No acquisition quota, automatic transfer, authorization or release.
