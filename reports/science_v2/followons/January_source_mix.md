# January source mix at 4.04B supervised characters

**Recommendation for Plum and Eigen, 1 January 2027. Use cap 4 on v0.6.1** with exponent 0.75 and unchanged within-source family weighting. Allocate 4,040,000,000 tactic and EOS characters per run at d = 2,048. All 11 permissive sources receive positive shares. Exclude `nemotron_cc_by_sa`.

Cap 4 keeps the seven smallest sources at four average passes. The four largest remain below the cap. This gives the two new sources, `research_libs` and `left_to_solve`, a combined 48.64M characters (1.2040%). The overall budget is 2.28 times the sum of the per-source unique counts.

Cap 6 moves 96.74M characters (2.395 percentage points) from the four largest sources to the seven smallest. It increases the new sources to 72.96M characters and reduces the share of `goedel_v2` by 1.565 points. The cost is six average passes through six sources, including `computational_certs` with just three families. Within-source weighting can repeat individual examples more often than the average. I favor limiting repeats while preserving the new sources. This is a sampling judgment. The audit did not compare training outcomes under the two caps.

## v0.6.1 · Production candidate

[Exact input counts, shares and character allocations](January_source_mix_v061.json) come from the 11-key audit in Eagle's `prover-euler` check-in 70 (`d8eec9b0`, January shakedown §8). The sum **1,768,537,080** counts unique trainable characters within each source after exclusions. The broader 2.047B corpus figure uses a different counting basis. The cap calculation uses the training audit.

| Config | Unique chars | Cap 4 share | Passes | Cap 6 share | Passes |
|---|---:|---:|---:|---:|---:|
| `goedel_v2` | 1,315,363,690 | 61.6321% | 1.893 | 60.0674% | 1.845 |
| `stp_lean` | 176,674,870 | 13.6743% | 3.127 | 13.3271% | 3.047 |
| `nemotron_cc_by` | 134,928,243 | 11.1712% | 3.345 | 10.8876% | 3.260 |
| `lwm_filtered` | 84,241,237 | 7.8463% | 3.763 | 7.6471% | 3.667 |
| `numina` | 21,428,996 | 2.1217% | 4.000 | 2.7391% | 5.164 |
| `mathlib` | 11,284,413 | 1.1173% | 4.000 | 1.6759% | 6.000 |
| `research_libs` | 8,065,906 | 0.7986% | 4.000 | 1.1979% | 6.000 |
| `formalpedia_core` | 7,487,161 | 0.7413% | 4.000 | 1.1120% | 6.000 |
| `workbook` | 4,919,215 | 0.4871% | 4.000 | 0.7306% | 6.000 |
| `left_to_solve` | 4,094,812 | 0.4054% | 4.000 | 0.6081% | 6.000 |
| `computational_certs` | 48,537 | 0.0048% | 4.000 | 0.0072% | 6.000 |
| **Total** | **1,768,537,080** | **100%** | | **100%** | |

### Production notes

- Use `cap_4.shares` from the JSON as the `shares` field of Eagle's audit input. Keep all eleven entries even when rounded display percentages are small. Use the v0.6.1 data root with inline flags and no sparse overlay. Regenerate the auxiliary tables with the selected shares so that the fingerprint, weighted mean lengths, dev sampling and reported mix cost all correspond to this run.
- These fractions target **supervised characters**. Eagle's loader divides each fraction by the corresponding weighted mean supervised length and normalizes to obtain the row draw probabilities. Keep the existing √-family rule, the original-family-size rule for certificates, uniform Mathlib training rows and duplicate-helper exclusions.
- The shakedown's reported 9.48 processed characters per supervised character used the old nine shares. Reweighting the rounded per-source coefficients in §8 gives **about 9.379 at cap 4 and 9.385 at cap 6**. These are estimates. Recompute from full precision for the final spec.
- At the 1,200-character window, `left_to_solve` has the largest projected fraction (6.60%) and `research_libs` has the largest drop fraction (0.56%). Their projected tactic-identifier survival rates are 95.8% and 95.0%. In `stp_lean` the 2.92% collision rate concerns projected states, with just 0.05% of eligible rows projected.
- **Projection guard for Eagle.** At `d8eec9b0`, when context must be cut and the first target occupies 1,199 or 1,200 characters, the two-character omission marker can overflow the prompt. A synthetic CPU check with a 192-character tactic reproduced 1,395 and 1,396 positions against a 1,394-position rotary buffer. After the oversize-target check, return just the target if there is insufficient room for the marker. This remedy passed 2,402 synthetic cases locally. The frequency in the corpus is unknown. Keeping the intact target and changing only the marker preserves the character counts used here.

## v0.6 · Fallback only

[Exact fallback counts, shares and character allocations](January_source_mix_v06.json) use Eagle's check-in 69 (`4e1dc8e4`) with the v0.6 exclusion overlay. The target remains 4.04B. Cap 4 binds on eight sources. Cap 6 binds on five and moves 126.04M characters away from `goedel_v2`. Use only the map matching the data version.

| Config | Unique chars | Cap 4 share | Passes | Cap 6 share | Passes |
|---|---:|---:|---:|---:|---:|
| `goedel_v2` | 1,206,818,445 | 68.2118% | 2.283 | 65.0919% | 2.179 |
| `nemotron_cc_by` | 97,264,347 | 9.6301% | 4.000 | 9.8460% | 4.090 |
| `stp_lean` | 95,946,911 | 9.4997% | 4.000 | 9.7458% | 4.104 |
| `lwm_filtered` | 84,241,237 | 8.3407% | 4.000 | 8.8397% | 4.239 |
| `numina` | 19,867,746 | 1.9671% | 4.000 | 2.9507% | 6.000 |
| `mathlib` | 11,284,413 | 1.1173% | 4.000 | 1.6759% | 6.000 |
| `formalpedia_core` | 7,487,161 | 0.7413% | 4.000 | 1.1120% | 6.000 |
| `workbook` | 4,920,410 | 0.4872% | 4.000 | 0.7308% | 6.000 |
| `computational_certs` | 48,537 | 0.0048% | 4.000 | 0.0072% | 6.000 |
| **Total** | **1,527,879,207** | **100%** | | **100%** | |

## Reproduction and checks

The input `C_s` is the count of stripped tactic characters plus one EOS for each unique ordered goal-list and tactic pair in source `s`. The audit applies the empty-row and 192-character tactic filters, holdouts and shared-cluster guard, dev bucket, duplicate-helper removal and projection drops first. Counts are deduplicated per source. Cross-source duplicates may still exist.

[The source-mix script](../../../scripts/source_mix.py) allocates `min(cap × C_s, λ × C_s^0.75)` characters to each source. The common multiplier λ makes allocations sum to 4.04B. An independent bisection solution agreed to within 0.00001 character per source before rounding for both releases and both caps. The JSON assigns leftover whole characters by largest fractional remainder. Each allocation differs from its ideal by less than one character and respects its cap. The allocations sum exactly to the run budget. Display percentages are rounded. Actual sampled totals fluctuate around these targets.

Run from the repository root. The script prints percentages to two decimal places, so the smallest positive fraction can display as 0.00%.

```bash
work=$(mktemp -d)
for version in v061 v06; do
  file="reports/science_v2/followons/January_source_mix_${version}.json"
  python3 -c 'import json,sys; json.dump(json.load(open(sys.argv[1]))["unique_sup_chars"], sys.stdout)' "$file" > "$work/input_${version}.json"
  for cap in 4 6; do
    python3 scripts/source_mix.py "$work/input_${version}.json" --T 4040000000 --alpha 0.75 --cap "$cap"
  done
done
```
