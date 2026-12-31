# E33 · Retrieving earlier declarations from the same file

E32 suggests a large gap when useful identifiers are absent. Test a minimal way to find such names without consulting any human proof of the target. Freeze two rankers for both existing 512-site development panels. Use only the current goal and the earlier lines of the actual source prefix. Omit the target declaration header. No imported premise index, training, label access or use of the current theorem name for ranking. Apply the usual declaration-token safety exclusion after proposing. Access to earlier source is additional context over a goal-only model.

* Extract earlier theorem, lemma, definition and abbreviation spellings with a simple header pattern. Rank by recency, or by inverse-document-frequency weighted Jaccard similarity between the conclusion after the turnstile and earlier header text. Include symbols and identifiers, ignore ordinary brackets and short variable names. Recency breaks ties. Include the earlier declaration name as a term. No namespace resolution. Comments, local notation and shadowing may produce invalid suggestions.
* Compare both with the E24 goal-name heuristic. Give each eight slots. Try one simp list of one name per slot. Use the same strict grammar, declaration exclusion, postlude and clean cold recheck as E24. No target-dependent backfilling. The primary denominator is all 512 sites per panel. Extra proofs here are beyond the original 74 / 75 automation unions, with the goal-name arm added separately. Report standalone costs and a comparison limited to the smaller number of distinct calls per site. An empty proposal counts against the slot budget.
* Only after freezing and replaying all proposals, check exact spelling overlap with absent identifiers in E32. Measure how many absent-list successes have any hit in the complete candidate set and how many survive each ranking. An identifier match need not produce a proof. No protected material and no training from these diagnostic labels.

## Results · 07:53 UTC

All results are cumulative verified sites on each 512-root panel. A call is one novel eligible script within a site's slate. First-check and replay seconds include cached scripts at their standalone cost. The additional column excludes the E32 automation unions. A fixed eight-slot comparison gives local rankers many more actual calls than the goal method.

| Panel | Policy | 1 / 2 / 4 / 8 | Extra | Calls | First + repeat s |
|---|---|---|---:|---:|---:|
| Main | Goal names | 35 / 44 / 49 / 49 | 0 | 1,262 | 3,539 + 172 |
| Main | Recent | 41 / 52 / 62 / 75 | 32 | 3,667 | 10,202 + 576 |
| Main | Similar | 41 / 51 / 64 / 74 | 30 | 3,659 | 10,167 + 566 |
| Additional | Goal names | 34 / 41 / 44 / 44 | 0 | 1,377 | 3,992 + 176 |
| Additional | Recent | 32 / 41 / 50 / 59 | 18 | 3,661 | 10,956 + 461 |
| Additional | Similar | 30 / 42 / 51 / 59 | 19 | 3,660 | 11,355 + 463 |

**Earlier declarations were useful.** The 74 / 75 baseline unions expanded to 112 / 97 across the three policies. With 1,212 / 1,321 matched distinct calls, recency added 22 / 11 sites beyond the existing symbolic union and the goal method added zero. The corresponding similarity gains were 17 / 13. At matched calls the overall totals for recency and goal names were 53 versus 47 and 42 versus 42. Both paired file intervals included zero. Much of the value was solving different sites. At 3,657 matched calls, similarity versus recency was 74 versus 75 and 59 versus 59. Prefer recency as a simple control.

Of 51 / 45 reference-assisted extra successes with names absent from the model input in E32, the full same-file candidate set contained an exact absent identifier on 39 / 29. The first eight recent names hit 33 / 24 and the first eight ranked names hit 34 / 22. Neither count entails successful application. Six sites per panel had no earlier extracted declarations.

**Audit.** E33 had zero timeouts and verified every credited script twice under the original theorem name. An additional rename diagnostic passed 333 of 337 and 260 of 281 unique scripts when replacing names wholesale. The replacement interfered with translation attributes such as to_additive or to_dual and in some cases changed namespace or elaboration behavior. Keep these unsuccessful diagnostics in the ledger. With the original qualified name and a unique suffix, all **337 / 281** freshly named scripts passed independent compilation with allowed axioms, preserving every theorem count. No proof text, attribute or header type was changed. The original main and additional sweeps consumed 20,219.07 / 21,865.18 CPU seconds and 435.10 / 473.30 wall seconds. The suffix audit used another 1,808.09 CPU seconds.

Reproduce with `THREADS=1 CORES=16-20 bash track_d/cpu.sh track_d.local_retrieval main`, then substitute `track_d.local_audit` for the suffix audit. Repeat both with `additional`. Historical whole-name replacement is in 7e44753. Keep the E24 and E30 primary controls unchanged, and report marginal coverage after this stronger control separately.

## E24 residuals · post hoc

Combining E33 with the existing E24 root and second-state identifier controls gives 114 of 512 distinct sites. In seed 29 stream 0 / 1 followed by seed 41 stream 0 / 1, root eight-slot extras dropped to 0 / 0 / 1 / 0 for 11M T, 1 / 3 / 2 / 2 for 11M C, 1 / 1 / 2 / 1 for 38M T, and 1 / 0 / 1 / 2 for 38M C. The original 11M and 38M C totals across these correlated runs were 24 and 26 extra occurrences. Only eight and four remain. This broad union costs more calls than a single policy. It measures complementarity to an expanded automation portfolio. Preserve the matched-cost comparisons. Reproduce via `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.local_margins e24`.
