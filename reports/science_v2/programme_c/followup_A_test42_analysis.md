# Follow-up A, step 4 (miniF2F Test, search seed 42): Science analysis

**Science (Fred, swart), 2026-12-31 09:23 CET.**
- **Prereg:** `followup_A_budget32_prereg.md` (frozen; Amendments 1–2; Test rules identical to Valid, never pooled with Valid).
- **Data:** Zahedi's step-4 report `reports/track_d2/programme_c/2026-12-31_followup_A_test_42.md` (`track-d2-zahedi`, check-in 882). Aggregates only.
- **Scope: descriptive, with potential training exposure.** The v0.3.2 checkpoints trained on all published pairs; the locked test was spent on 27 Dec. Test 41 (step 3) is still running. **The C3 restart comparison waits for its report.**

## 1. Fidelity
- All 12 cells complete: 2,411 eligible re-runs, 272 search closes, 231 cold verifications.
- The 50 original false closes stay unverified. F1 = 0 in every cell. The Test F2 sample (first 50 D8-42M s1 pairs, search seed 41) stayed clean.
- 18 harness errors, all coinciding with replay mismatches. No search hit the 1,800 s clock.
- **Cost:** 87.11 CPU-h, about 44.5 card-h (shared with Test 41).

## 2. Primary: verified rate at 32 expansions (mean of 2 training seeds, n = 488 per architecture)

| architecture | @8 | @16 | **@32** | gain 8 → 32 | Valid two-seed mean @32 (for reference, not pooled) |
|---|---|---|---:|---:|---:|
| **R-LN-21M** | 18.2 | 24.2 | **27.9%** | +9.6 | 27.9% |
| R-LN-42M | 17.0 | 19.9 | 24.2% | +7.2 | 26.3% |
| D4-42M | 16.2 | 20.5 | 23.8% | +7.6 | 25.3% |
| G4-42M | 15.0 | 19.9 | 23.2% | +8.2 | 24.4% |
| D8-42M | 16.0 | 19.9 | 22.5% | +6.6 | 25.0% |
| D8-84M | 13.3 | 18.9 | 21.5% | +8.2 | 23.5% |

- **Budget pays on Test as on Valid.** All cells went 467 → 601 → 698 of 2,928 (15.9% → 20.5% → 23.8%), so +4.6 and +3.3 points per doubling. No saturation at 32.
- **R-LN-21M is first at every budget.** The largest dense model (D8-84M) is last at 8 and at 32.

## 3. Secondary: paired contrasts H1–H5 (pooled over 2 training seeds, 488 pairs, exact two-sided McNemar; descriptive, 15 tests)

| contrast | budget | per training seed Δ (pts) | **pooled b/c** | **Δ (pts)** | **p** |
|---|---|---|---|---:|---:|
| **H1 R-LN-21M − D8-42M** | 8 | +3.7 / +0.8 | 37/26 | +2.3 | 0.21 |
| | 16 | +1.6 / +7.0 | 46/25 | +4.3 | 0.017 |
| | 32 | +3.7 / +7.0 | **45/19** | **+5.3** | **0.0016** |
| **H2 R-LN-42M − D8-84M** | 8 | +2.0 / +5.3 | 40/22 | +3.7 | 0.030 |
| | 16 | +1.2 / +0.8 | 39/34 | +1.0 | 0.64 |
| | 32 | +3.3 / +2.0 | 41/28 | +2.7 | 0.15 |
| H3 R-LN-42M − D4-42M | 8 / 16 / 32 | | 34/30, 31/34, 31/29 | +0.8 / −0.6 / +0.4 | 0.71 / 0.80 / 0.90 |
| H4 G4-42M − D4-42M | 8 / 16 / 32 | | 28/34, 28/31, 27/30 | −1.2 / −0.6 / −0.6 | 0.53 / 0.79 / 0.79 |
| H5 D8-42M − D4-42M | 8 / 16 / 32 | | 34/35, 36/39, 38/44 | −0.2 / −0.6 / −1.2 | 1.0 / 0.82 / 0.58 |

### Reading
1. **H1 at 32 is the strongest signal in follow-up A.** It is +5.3 points, positive in both training seeds, and its p = 0.0016 **survives a Holm correction over this step's 15 tests** (adjusted 0.024). No other test survives.
   - **Direction replicates across panels:** Valid two-seed H1 at 32 was +2.9 (p 0.015). Valid and Test are not pooled, as preregistered.
2. **H2 holds its direction but is not significant on Test seed 42** (+2.7 at 32, p 0.15; Valid +2.9, p 0.024).
3. **H3–H5 are noise at every budget,** as on Valid. R-LN-42M is not distinguishable from the shallow dense D4-42M, and neither gating nor dense depth 8 vs 4 matters.
4. **Reading of the mechanism (unchanged from Valid):** R-LN looks like a shallow model with good proposal diversity under search, not like added depth. This fits Probe 1 A2 and Pilot 2 from tonight: running the loop deeper costs solves, and training it deeper gives none.

### Caveats
- **Exposure:** these checkpoints may have seen miniF2F Test proofs in training. Exposure could favour either architecture (memorisation capacity differs by size and depth), so H1 is **not** a clean generalisation result.
- **Same items across contrasts:** all contrasts reuse the same 244 targets.
- **One search seed so far:** the Test 41 report adds a second.
- **Missing pieces:** the C3 restart comparison and the two-seed Test summary come with step 3.

## 4. For January
- **Evaluate at ≥ 32 expansions, with the 8 / 16 / 32 curve.** H1 is +2.3 (n.s.) at 8 and +5.3 at 32.
- **Matched-size reading:** R-LN-21M beats a dense model with twice its parameters (D8-42M) on both panels at 32. Its advantage over the size-matched shallow dense model (D4) is not established (H3 is null at 42M).
- This supports R-LN-inj-100M against D-100M as the January comparison, scored at high budget. **It does not support recurrence as added depth** (Pilot 2, Probe 1 A2).
