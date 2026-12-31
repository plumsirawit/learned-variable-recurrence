# Follow-up A, step 3 (miniF2F Test, search seed 41), the two-seed Test summary, and follow-up A conclusions

**Science (Fred, swart), 2026-12-31 11:22 CET.**
- **Prereg:** `followup_A_budget32_prereg.md` (frozen; Amendments 1–2).
- **Data:** Zahedi's `reports/track_d2/programme_c/2026-12-31_followup_A_test_41.md` (`track-d2-zahedi`, check-in 889). Aggregates only.
- **Earlier steps:** `followup_A_valid41_analysis.md`, `followup_A_valid42_analysis.md`, `followup_A_test42_analysis.md`.
- **Scope: descriptive, with potential training exposure on Test.** Valid and Test are never pooled.
- **Follow-up A is complete:** all 4 steps, 48 cells.

## 1. Fidelity (step 3)
- 12 / 12 cells: 2,401 eligible re-runs, 247 closes, 222 cold verifications.
- The 47 original false closes stay unverified. F1 = 0 in every cell. The Test F2 sample (50 / 50 pairs) matched.
- 13 harness errors, all coinciding with replay mismatches. No 1,800 s clock hits.
- **Cost:** 108.70 CPU-h, about 42.4 card-h (shared with Test 42).

## 2. Verified rate at 32 expansions on Test (mean of 2 training seeds, n = 488 per architecture and search seed)

| architecture | Test seed 41 @8 / @16 / @32 | Test seed 42 @8 / @16 / @32 | **Test two-seed mean @32** | Valid two-seed mean @32 |
|---|---|---|---:|---:|
| **R-LN-21M** | 19.3 / 24.8 / 26.8 | 18.2 / 24.2 / 27.9 | **27.4%** | 27.9% |
| R-LN-42M | 17.8 / 21.1 / 26.2 | 17.0 / 19.9 / 24.2 | 25.2% | 26.3% |
| G4-42M | 16.4 / 19.7 / 24.0 | 15.0 / 19.9 / 23.2 | 23.6% | 24.4% |
| D4-42M | 15.0 / 18.9 / 22.1 | 16.2 / 20.5 / 23.8 | 23.0% | 25.3% |
| D8-42M | 16.2 / 19.7 / 22.3 | 16.0 / 19.9 / 22.5 | 22.4% | 25.0% |
| D8-84M | 13.7 / 18.6 / 22.3 | 13.3 / 18.9 / 21.5 | 21.9% | 23.5% |

- **Budget:** all cells went 480 → 599 → 702 (seed 41) and 467 → 601 → 698 (seed 42) of 2,928, about +4 points per doubling. No saturation at 32 on either panel.
- **Ranking:** R-LN-21M is first and R-LN-42M second at 32 on **all four** panel × search-seed blocks. D8-84M, the largest model, is last or tied last on all four.

## 3. Paired contrasts H1–H5 on Test (exact two-sided McNemar on pooled training seeds; descriptive, 15 tests per block)

| contrast | budget | seed 41: b/c, Δ, p | seed 42: b/c, Δ, p | **both Test seeds: b/c, Δ, p** |
|---|---|---|---|---|
| **H1 R-LN-21M − D8-42M** | 8 | 42/27, +3.1, 0.091 | 37/26, +2.3, 0.21 | 79/53, +2.7, 0.029 |
| | 16 | 50/25, +5.1, 0.005 | 46/25, +4.3, 0.017 | **96/50, +4.7, 0.0002** |
| | 32 | 48/26, **+4.5, 0.014** | 45/19, **+5.3, 0.0016** | **93/45, +4.9, 5e-5** |
| **H2 R-LN-42M − D8-84M** | 8 | 39/19, +4.1, 0.012 | 40/22, +3.7, 0.030 | **79/41, +3.9, 0.0007** |
| | 16 | 36/24, +2.5, 0.16 | 39/34, +1.0, 0.64 | 75/58, +1.7, 0.17 |
| | 32 | 41/22, +3.9, 0.023 | 41/28, +2.7, 0.15 | 82/50, +3.3, 0.007 |
| H3 R-LN-42M − D4-42M | 8 / 16 / 32 | +2.9 / +2.3 / +4.1 (p 0.11 / 0.24 / 0.033) | +0.8 / −0.6 / +0.4 | +1.8 / +0.8 / +2.3 (p 0.14 / 0.55 / 0.076) |
| H4 G4-42M − D4-42M | 8 / 16 / 32 | +1.4 / +0.8 / +1.8 | −1.2 / −0.6 / −0.6 | +0.1 / +0.1 / +0.6 (p ≥ 0.66) |
| H5 D8-42M − D4-42M | 8 / 16 / 32 | +1.2 / +0.8 / +0.2 | −0.2 / −0.6 / −1.2 | +0.5 / +0.1 / −0.5 (p ≥ 0.72) |

- **The two-search-seed pool is optimistic.** Both seeds use the same 244 targets and checkpoints, so item effects are shared and the pooled p-values are anti-conservative. The more conservative reading is per search seed:
  - **H1 at 32 is significant at 5% in each Test seed separately** (p 0.014 and 0.0016);
  - **it is positive in all 4 training-seed × search-seed cells** (+5.3, +3.7, +3.7, +7.0);
  - it is nominally significant on Valid (+2.9, p 0.015, both Valid seeds).
- **Multiplicity:** in Test 42, H1 at 32 survives Holm over 15 tests (adjusted 0.024). In Test 41 nothing survives Holm (smallest adjusted p is 0.078, for H1 at 16). In the optimistic two-seed pool, H1 at 16 and 32 and H2 at 8 survive Holm.

### False-close sensitivity (added 13:05, after Eagle's driver diagnosis)
- Targets that falsely closed at 8 expansions were not re-run (prereg §2), so they count as permanent misses.
- **False closes at 8, D8-42M against R-LN-21M:** Test 41 12 / 4; Test 42 6 / 6; Valid 42 6 / 1.
- **Worst case for H1 at 32** (every D8 false close a solve): Test 41 +4.5 → ≥ +2.9; Test 42 unchanged at +5.3; Valid 42 −1.0 at most. **The direction holds in every block.**

## 4. C3, restart portfolio (Test; preregistered, budget-matched in expansions, not in calls)
- **Result:** a single 16-expansion run (seed 41) verified **599**; the union of the two 8-expansion runs (seeds 41 and 42) verified **610**. Single-only 74, portfolio-only 85, exact p = 0.43.
- **Comparison with Valid:** the direction is the same as on Valid step 1 (617 vs 641). Restarts are at least as good as one longer search, which is consistent with the diversity reading, but not significant.
- **Call matching:** indeterminate. The original 8-expansion runs lack call counts.
- The 32-vs-restarts comparison needs 4 seeds and is not extrapolated.

## 5. Follow-up A conclusions (all 4 steps)
1. **Budget pays everywhere:** about +4 points per doubling from 8 to 32 expansions, on both panels, with no saturation. **January evaluations should score at ≥ 32 expansions** and report the 8 / 16 / 32 curve.
2. **The recurrent advantage over dense at equal or larger size (H1, H2) is the consistent signal of Programme C's evaluation.**
   - It is positive in all 4 panel × search-seed blocks for H1. It grows from 8 to 16–32 on Valid, and is already present at 8 on Test.
   - H1 at 32 is individually significant in 3 of the 4 blocks (Valid two-seed pool, Test 41, Test 42).
   - **Caveats:** possible training exposure on Test; the same 244 items within a panel; 15 descriptive tests per block; one training pair (2 seeds) per architecture.
3. **It is not an advantage over the shallow dense model of the same size.**
   - H3 (R-LN-42M vs D4-42M) is mixed: Test 41 +4.1 at 32 (p 0.033), Test 42 +0.4, Valid +1.0.
   - H4 (gating) and H5 (dense depth) are null everywhere.
   - **Reading:** R-LN behaves like a cheap shallow proposer with good diversity under search. Tonight's swart pilots agree: running the loop deeper costs about 2 points (Probe 1 A2, p 0.006), and training it deeper gives nothing (Pilot 2 H-D1).
4. **More dense parameters do not help:** D8-84M is last or tied last everywhere.

## 6. For the January prereg (input to Ribeiro's recommendation; Science writes the superseding prereg after 31 Dec 23:59)
- **Primary comparison:** R-LN-inj-100M vs D-100M (and D-650M as the equal-FLOP reference), **scored at ≥ 32 expansions**, paired, on 4.37 only (see the 4.37 re-baseline note).
- **Prediction to test:** the H1-type advantage persists at 100M. A **shallow dense control at matched size** is needed to separate "recurrence" from "shallow and diverse".
- **Keep r̄ about 3, and no test-time depth scaling** (Pilot 2, A2).
