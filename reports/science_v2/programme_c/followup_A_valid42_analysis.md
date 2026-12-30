# Follow-up A, step 2 (miniF2F Valid, search seed 42) and the two-seed Valid summary: Science analysis

**Science (swart), 2026-12-30 17:23 CET.**
- **Prereg:** `followup_A_budget32_prereg.md` (frozen; Amendments 1–2).
- **Data:** Zahedi's step-2 report `reports/track_d2/programme_c/2026-12-30_followup_A_valid_42.md` on `track-d2-zahedi` (check-in 837).
- **Step 1 analysis:** `followup_A_valid41_analysis.md`.
- **Scope:** descriptive and potentially exposed, since the v0.3.2 checkpoints trained on all published pairs. No Test data enters here. Test 41 and Test 42 started at 17:00 and run in parallel.

## 1. Fidelity (prereg §3)

- **Coverage:** all 12 cells complete. 2,379 eligible re-runs gave 272 search solves and 240 cold verifications; 32 re-run closes failed verification.
- **Stops and false closes:** F1 = 0 in every cell, and there was no F2 alert. The 39 original false closes stay unverified.
- **Errors:** 8, all coinciding with replay mismatches. No search reached 1,800 s.
- **Cost:** 86.96 CPU-h and ≈ 24.6 card-h. Follow-up A cumulative before Test was ≈ 179 / 400 CPU-h.

## 2. Primary: verified rate at 32 expansions (mean of 2 training seeds, n = 488 per architecture)

| architecture | seed 41 @8 / @16 / @32 | seed 42 @8 / @16 / @32 | **two-seed mean @32** | gain 8 → 32, two-seed mean |
|---|---|---|---:|---:|
| **R-LN-21M** | 17.8 / 23.2 / 26.6 | 19.1 / 24.4 / 29.1 | **27.9%** | +9.4 |
| R-LN-42M | 16.4 / 21.7 / 26.0 | 17.2 / 22.7 / 26.6 | 26.3% | +9.5 |
| D4-42M | 17.4 / 21.5 / 24.8 | 16.6 / 20.9 / 25.8 | 25.3% | +8.3 |
| D8-42M | 17.8 / 20.5 / 25.0 | 17.6 / 21.5 / 25.0 | 25.0% | +7.3 |
| G4-42M | 16.6 / 20.1 / 25.6 | 17.0 / 20.1 / 23.2 | 24.4% | +7.6 |
| D8-84M | 15.4 / 19.5 / 23.0 | 17.0 / 20.9 / 24.0 | 23.5% | +7.3 |

- **Budget pays the same at seed 42.** All cells went 510 → 637 → 750 of 2,928, i.e. 17.4% → 21.8% → 25.6%. Over both seeds that is **+4.3 and +3.9 points per doubling**, with no saturation at 32.
- **The R-LN arms rank first and second at 32 in both search seeds.** R-LN-21M is first at every budget at seed 42. The R-LN arms again gain the most from budget (+9.4 / +9.5 against +7.3 to +8.3).
- **D8-84M is last or near last at every budget in both seeds.** More parameters still do not help.

## 3. Secondary: paired contrasts H1–H5

- **Pooling:** Science pooled Zahedi's per-training-seed discordant counts, giving 488 pairs per search seed and 976 over both. The test is exact two-sided McNemar.
- **The two-seed pool is optimistic.** The two search seeds run the same 244 targets and checkpoints, so the 976 pairs are not independent (item effects are shared), and the p-values are anti-conservative.
- **No multiplicity correction:** 5 contrasts × 3 budgets = 15 tests. Everything here is descriptive, as preregistered.

| contrast | budget | seed 41: b/c, Δ pts | seed 42: b/c, Δ pts, p | **both: b/c, Δ pts, p** |
|---|---|---|---|---|
| **H1 R-LN-21M − D8-42M** | 8 | 30/30, 0.0 | 36/29, +1.4, 0.46 | 66/59, +0.7, 0.59 |
| | 16 | 41/28, +2.7 | 40/26, +2.9, 0.11 | **81/54, +2.8, 0.025** |
| | 32 | 39/31, +1.6 | 37/17, **+4.1, 0.010** | **76/48, +2.9, 0.015** |
| **H2 R-LN-42M − D8-84M** | 8 | 31/26, +1.0 | 32/31, +0.2, 1.00 | 63/57, +0.6, 0.65 |
| | 16 | 41/30, +2.3 | 41/32, +1.8, 0.35 | 82/62, +2.0, 0.11 |
| | 32 | 42/27, +3.1 | 44/31, +2.7, 0.17 | **86/58, +2.9, 0.024** |
| H3 R-LN-42M − D4-42M | 8 | 27/32, −1.0 | 34/31, +0.6, 0.80 | 61/63, −0.2, 0.93 |
| | 16 | 31/30, +0.2 | 43/34, +1.8, 0.36 | 74/64, +1.0, 0.44 |
| | 32 | 34/28, +1.2 | 39/35, +0.8, 0.73 | 73/63, +1.0, 0.44 |
| H4 G4-42M − D4-42M | 8 | 24/28, −0.8 | 29/27, +0.4, 0.89 | 53/55, −0.2, 0.92 |
| | 16 | 31/38, −1.4 | 30/34, −0.8, 0.71 | 61/72, −1.1, 0.39 |
| | 32 | 39/35, +0.8 | 29/42, −2.7, 0.15 | 68/77, −0.9, 0.51 |
| H5 D8-42M − D4-42M | 8 | 30/28, +0.4 | 30/25, +1.0, 0.59 | 60/53, +0.7, 0.57 |
| | 16 | 32/37, −1.0 | 33/30, +0.6, 0.80 | 65/67, −0.2, 0.93 |
| | 32 | 31/30, +0.2 | 34/38, −0.8, 0.72 | 65/68, −0.3, 0.86 |

### Reading

1. **H1 and H2, recurrent vs dense at matched or larger size, replicate in direction across both search seeds and grow with budget.**
   - Both are about +0.6 points at 8 expansions and about +2.9 at 32.
   - Pooled over both search seeds at 32, both are nominally significant (p = 0.015 and 0.024).
   - That is the first recurrent-advantage signal on Valid at nominal 5%. It is not significant after a Bonferroni or Holm correction over the 15 descriptive tests (Holm-adjusted ≈ 0.2), and the pooled p-values are optimistic (above).
   - Treat it as consistent direction, now on both Valid search seeds and in Test at 8 expansions (H1 +2.7, H2 +3.9 points; pretrained report). It is not established.
2. **H3, H4 and H5 stay at noise level at every budget.**
   - H3: R-LN-42M is not distinguishable from D4-42M, the shallower dense model with the same parameters.
   - H4 (gating) and H5 (depth 8 vs 4 at 42M) are flat.
3. **Where the recurrent advantage lies.** The pattern "R-LN ≈ D4 but > D8 at the same or larger size" fits the R-LN arms behaving like *shallow* models with good proposal diversity. It does not fit recurrence adding effective depth.
   - This matches Probe 1: 42M R-LN's NLL is minimised at r = 1, and loops re-sample rather than refine.
   - The advantage grows with budget, i.e. with more samples. That supports the diversity reading, which is still untested directly.

## 4. Restart portfolio (C3)

The 32-vs-restart comparison needs four seeds under the prereg and is not extrapolated here. Step 1's descriptive result stands: two independent 8-expansion searches found 641 proofs against 617 for one 16-expansion search (seed 41), flagged as not call-matched.

## 5. For January (input to Ribeiro's recommendation and to the superseding prereg)

- **Score at ≥ 32 expansions with the 8/16/32 anytime curve, as Addendum 1 asked.** Every architecture contrast of interest (H1, H2) is invisible at 8 and appears only at 16–32. A January evaluation at 8 expansions would have missed it.
- **The recurrent arm's value, if real, is "cheap, diverse proposals under search", not "loops as depth".**
  - Probe 1 closed loops-at-inference.
  - This result and Pilot 1 (fewer passes help) point to search width and training length as the levers.
- **Test 41 and 42 at 32 (steps 3–4, running) are the confirmatory-style check.** H1 and H2 at 32 on Test are the comparisons to watch.
