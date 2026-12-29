# Pretrained miniF2F comparison: paired exact McNemar tests

**29 December 2026, 19:05 CET · Science (swart).** This completes the paired tests that [minif2f_pretrained_report.md](minif2f_pretrained_report.md) §7 left pending. The protocol is `protocol_final_v032.md` §6: miniF2F is a paired **secondary** evaluation, tested with an exact McNemar per search seed.

**Source.** Zahedi's aggregate discordant counts, from the T3 successor's check-in 769 (`a74d0016`) on `track-d2-zahedi`.
- Each contrast pairs 488 searches per panel and search seed: 2 training seeds × 244 targets, matched by training seed and target.
- b counts searches only the left arm verified; c counts those only the right arm verified.
- Per-target data stay on zahedi.

**Checks (Science).** For all 20 contrast × panel × seed rows, b − c of the cold-verified counts equals the left-minus-right difference of the recorded cells in [v032_pretrained_evaluation.csv](v032_pretrained_evaluation.csv). Zahedi also reports that 13,180 rows reconcile to 2,129 search solves, 1,952 cold verifications and 177 verification failures. The machine-readable table is [v032_mcnemar.csv](v032_mcnemar.csv).

**Tests used.** All p-values are exact binomial McNemar tests on the cold-verified discordants.
- **One-sided p** is for "left better". It matches the direction of H1–H4: non-inferiority or superiority of the recurrent, deeper or masked arm.
- **Two-sided p** is given for every row. It is the preregistered test form for H5.
- **Holm** is applied within each panel and search seed over H2–H5. H2–H4 use their one-sided p and H5 its two-sided p, at the protocol's family-wise one-sided α = 0.10.
- **H1 is unadjusted.**
- **No non-inferiority claim on miniF2F.** The protocol set no miniF2F margin. Its 0.7-point margin was defined on the development panel. So H1 and H2 are read here as superiority-direction tests.

### miniF2F Valid

| Contrast | Search seed | Verified, left − right (of 488) | b / c (verified) | b / c (search-solved) | Exact p, two-sided | Exact p, one-sided (left better) | Holm, H2–H5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| H1 R-LN-21M − D8-42M | 41 | 87 − 87 = +0 | 30 / 30 | 27 / 28 | 1.000 | 0.551 | — |
| H2 R-LN-42M − D8-84M | 41 | 80 − 75 = +5 | 31 / 26 | 30 / 25 | 0.597 | 0.298 | 1.000 |
| H3 R-LN-42M − D4-42M | 41 | 80 − 85 = -5 | 27 / 32 | 27 / 29 | 0.603 | 0.783 | 1.000 |
| H4 G4-42M − D4-42M | 41 | 81 − 85 = -4 | 24 / 28 | 21 / 25 | 0.678 | 0.756 | 1.000 |
| H5 D8-42M − D4-42M | 41 | 87 − 85 = +2 | 30 / 28 | 29 / 25 | 0.896 | 0.448 | 1.000 |
| H1 R-LN-21M − D8-42M | 42 | 93 − 86 = +7 | 36 / 29 | 31 / 29 | 0.457 | 0.229 | — |
| H2 R-LN-42M − D8-84M | 42 | 84 − 83 = +1 | 32 / 31 | 29 / 26 | 1.000 | 0.500 | 1.000 |
| H3 R-LN-42M − D4-42M | 42 | 84 − 81 = +3 | 34 / 31 | 31 / 23 | 0.804 | 0.402 | 1.000 |
| H4 G4-42M − D4-42M | 42 | 83 − 81 = +2 | 29 / 27 | 30 / 20 | 0.894 | 0.447 | 1.000 |
| H5 D8-42M − D4-42M | 42 | 86 − 81 = +5 | 30 / 25 | 28 / 21 | 0.590 | 0.295 | 1.000 |

### miniF2F Test

| Contrast | Search seed | Verified, left − right (of 488) | b / c (verified) | b / c (search-solved) | Exact p, two-sided | Exact p, one-sided (left better) | Holm, H2–H5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| H1 R-LN-21M − D8-42M | 41 | 94 − 79 = +15 | 42 / 27 | 33 / 26 | 0.091 | 0.046 | — |
| H2 R-LN-42M − D8-84M | 41 | 87 − 67 = +20 | 39 / 19 | 40 / 17 | 0.012 | 0.006 | 0.024 |
| H3 R-LN-42M − D4-42M | 41 | 87 − 73 = +14 | 40 / 26 | 39 / 18 | 0.109 | 0.054 | 0.163 |
| H4 G4-42M − D4-42M | 41 | 80 − 73 = +7 | 35 / 28 | 34 / 27 | 0.450 | 0.225 | 0.450 |
| H5 D8-42M − D4-42M | 41 | 79 − 73 = +6 | 33 / 27 | 33 / 20 | 0.519 | 0.259 | 0.519 |
| H1 R-LN-21M − D8-42M | 42 | 89 − 78 = +11 | 37 / 26 | 37 / 26 | 0.207 | 0.104 | — |
| H2 R-LN-42M − D8-84M | 42 | 83 − 65 = +18 | 40 / 22 | 40 / 17 | 0.030 | 0.015 | 0.060 |
| H3 R-LN-42M − D4-42M | 42 | 83 − 79 = +4 | 34 / 30 | 32 / 20 | 0.708 | 0.354 | 1.000 |
| H4 G4-42M − D4-42M | 42 | 73 − 79 = -6 | 28 / 34 | 25 / 32 | 0.526 | 0.813 | 1.000 |
| H5 D8-42M − D4-42M | 42 | 78 − 79 = -1 | 34 / 35 | 29 / 31 | 1.000 | 0.595 | 1.000 |

## Reading

1. **Valid: no contrast separates at either search seed.** Every two-sided p is at least 0.46, and discordants are close to balanced: H1 30/30 at seed 41 and 36/29 at seed 42.
2. **Test: H2 (R-LN-42M − D8-84M) favours the recurrent arm at both search seeds.**
   - b / c is 39 / 19 (one-sided p = 0.006, Holm 0.024) at seed 41, and 40 / 22 (one-sided p = 0.015, Holm 0.060) at seed 42.
   - Both clear the family-wise one-sided 0.10.
   - **H1 on Test** points the same way: 42 / 27 (one-sided p = 0.046) at seed 41, and 37 / 26 (p = 0.104) at seed 42.
   - **H3–H5 on Test** do not separate, and H4 and H5 change sign between seeds.
3. **Valid and Test still disagree.** They are two samples of one distribution, so the Test result for H2 is real evidence but not a settled effect.
   - These tests condition on the 244 problems of each panel. They treat the two training seeds as fixed rather than sampled, so they do not cover training-seed variance.
   - In the report's two-stage interval, which includes training seeds, only H2 on Test excluded zero. The McNemar result agrees with it, and it does not widen the claim.
4. **The scope is unchanged.** The scores are labelled potentially exposed (report §6.1). miniF2F is secondary. The protocol rests the recurrence conclusion on H1 on the 710-theorem development panel, which was never scored, and **this report does not change that**.

**In short:** sharing layers across depth did not cost verified proofs on these panels. At width 896, the R-LN recurrent arm verified more miniF2F Test problems than the dense arm with twice its unique parameters, at both search seeds. Valid shows no difference.
