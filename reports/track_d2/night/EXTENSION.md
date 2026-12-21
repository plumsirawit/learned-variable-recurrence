# Additional formal supply and replay · 21 December 2026

[Amended policy](AMENDMENT.md) · [Additional proof evidence](extension5_checks.json) · [Separate pack](extension5.json) · [Joint accounting](joint.json) · [Rights pins](../lineage.json)

**3,061,108 dense content tokens and 15,074 portable whole proofs** across two disjoint inventories on the same restored v3 BPE. No merged training snapshot. The earlier v2, v3, v4 and separate historical supplements overlap and must not be added. No new training, GPU work, scoring or release.

| Quantity | Frozen v5 | New supplement | Joint inventory |
|---|---:|---:|---:|
| Dense theorems | 31,985 | 267 | 32,252 |
| Definitions | 7,302 | 52 | 7,354 |
| Dense content | 3,039,748 | 21,360 | 3,061,108 |
| Distinct theorem type keys | 46,816 | 510 | 47,326 |
| Whole supervised proofs | 14,831 | 243 | 15,074 |
| Distinct whole answers within column | 11,848 | 205 | 12,042 |
| Whole answer positions | 515,204 | 7,652 | 522,856 |
| Overlapping suffixes | 2,893 | 43 | 2,936 |
| Suffix answer positions | 187,732 | 2,645 | 190,377 |
| Response labels with EOS | 720,660 | 10,583 | 731,243 |

## Rights and proof evidence

At pinned Mathlib 0c200c9b, 18 of 55 file alerts were references to compiler or project discussions, plans or mathematical consequences. [Document dispositions](../../../track_d2/extension5.py) bind only these files and their existing supervised or dense assignments. No external material was imported. The Apache-2.0 grant, exact notice, attribution, parser result, blob, revision, transformations, proof checks and tokenizer ancestry stay in private hash-bound records. No exclusively human authorship condition. Two passes agreed on all substantive evidence, with one unused import removed before the second pass.

All 510 additional theorem targets passed canonical compilation. For all 243 supervised parents, the original and fresh-name prefix agreed with the project on type, tracked references and allowed axioms. Independent CLI checks passed both variants. The 52 definitions remain on the dense source side. No prompt, statement or proof had to be truncated. The [builder](../../../track_d2/pack_extension5.py) screened the rendered bytes and checked parent, family, type and compacted record identities against v5. Two output trees matched byte for byte. The [independent accounting](../../../track_d2/supply_joint.py) repeated projection, rights, label and tokenizer checks and rejected each of 35 simulated supplemental ancestor revocations.

Of 56,078 historical assignments, 54,680 now have current records, 761 across 37 files remain outside on source review, 612 are portable verification exceptions and 25 are type repeats. The last two categories have separate records. Family assignments and type keys do not prove semantic independence. The prior Track E pilot adds three alternatives on existing problems, nine optional labels and zero new problems outside the table. No new-family pilot has been authorized.

## Reuse and cost

Only 194 new whole answer strings. In v5 then supplement order, 140,202 dense positions are covered by recurring 32-token windows, including 349 in the addition versus 308 when measured alone. No window crosses a declaration or includes EOS. Exact repeated text is a reuse diagnostic. Counting the rest as independent knowledge would be unjustified.

A future concatenated stream would have 3,100,714 positions including EOS, or 31 full global batches of 98,304 predictions and 53,289 remaining. A hypothetical 100-update window still lacks 6,729,687 predictions for one pass without repetition. This is neither a minimum nor a launch request. [Three-rank Gloo restarts](GLOO5.md) exercised frozen v5 only. The supplemental checks and two pack builds consumed about 0.79 CPU hours, excluding the joint census. [Ledger](../ledger.tsv)

## Sequential Lean observations

[Paired replay](actions5.json) covers **all 11,258** v5 multi-step action boundaries across 3,398 proofs. The earlier [5,293 observations](STREAMING.md) matched the exact prefix, original source, chain, display and goal count for 1,665 parents. The remaining 5,965 matched in both a new process per boundary and a private sequential process per theorem. Each used 12 workers, taking 1,025.35 and 309.16 seconds respectively. The two modes ran concurrently for part of this interval. Reuse of the earlier frontend state yielded 3.32 times the observed throughput on this increment. These are trusted training controls. No state or compiler output went to a model. This does not certify search, independent problem solving, final proof acceptance or any action in the supplement.

## Reproduce

Use the [private runbook](RUNBOOK.md), pinned sources, existing receipts and fresh output directories under the reservation guard. Compare existing copies read-only with the final command. Historical first pass more5a differs in code digest only. Use the reviewed second pass for packing. The last two action jobs require the pinned earlier probes and unchanged v5. The report writes a new receipt once.

```bash
python -m track_d2.extension5 more5b
python -m track_d2.pack_extension5 extra_pack_a
python -m track_d2.pack_extension5 extra_pack_b
python -m track_d2.action_v5 action5cold
python -m track_d2.action_v5 action5hot
python -m track_d2.action_v5 report
python -m track_d2.supply_joint
```
