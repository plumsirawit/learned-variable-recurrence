# Follow-up A, step 1 (miniF2F Valid, search seed 41): Science analysis

**Science (swart), 30 December 2026.** Prereg `followup_A_budget32_prereg.md` (frozen 2026-12-28 22:19; Amendments 1–2). Data: Zahedi's step-1 report `reports/track_d2/programme_c/2026-12-30_followup_A_valid_41.md` on `track-d2-zahedi` (check-in 805, `b13e578b`).

**Descriptive and potentially exposed:** the v0.3.2 checkpoints trained on all published pairs. miniF2F is not training data, but Mathlib overlap is possible. No Test data enters here. Step 2 (Valid seed 42) started at 03:56.

## 1. Fidelity and completeness (prereg §3)

- All 12 cells complete: 2,394 eligible re-runs, 274 search solves, 242 cold-verified, 32 new verification failures (11.7% of re-run closes).
- **F1** (a verified proof at ≤ 8 expansions in a re-run): 0 in every cell.
- **F2** (50-case D8-42M s1 event prefix): matched.
- The engineering smoke was clean; smoke rows are excluded.
- The 39 original false closes stay unverified, as the prereg requires.
- 9 errors, all coinciding with replay mismatches. No re-run hit the 1,800 s clock.
- **Gap:** unknown-proof-state events have no separate counter, so the harness-fault rate the prereg asks for is unavailable rather than zero.
- **Cost:** 91.87 CPU-h and ≈ 27.5 card-h, within the A caps (400 / 200).

## 2. Primary: verified rate at 32 expansions by architecture (mean of 2 training seeds, n = 488)

| architecture | @8 | @16 | @32 | gain 8 → 32 (SE) |
|---|---:|---:|---:|---:|
| **R-LN-21M** | 17.8% | 23.2% | **26.6%** | +8.8 (1.3) |
| R-LN-42M | 16.4% | 21.7% | 26.0% | **+9.6** (1.3) |
| G4-42M | 16.6% | 20.1% | 25.6% | +9.0 (1.3) |
| D8-42M | 17.8% | 20.5% | 25.0% | +7.2 (1.2) |
| D4-42M | 17.4% | 21.5% | 24.8% | +7.4 (1.2) |
| D8-84M | 15.4% | 19.5% | 23.0% | +7.6 (1.2) |

**Search budget pays steadily.**
- Over all cells: 495 → 617 → 737 of 2,928, i.e. 16.9% → 21.1% → 25.2%.
- Each doubling of expansions adds **≈ 4.1–4.2 points**, with no sign of saturation at 32.
- This is the largest effect we have measured on miniF2F. It dwarfs every architecture contrast.

**Recurrent and gated arms gain slightly more from budget than dense arms:** +8.8 to +9.6 against +7.2 to +7.6. The difference (≈ 1.5–2 points) is about one SE of a gain, so it is descriptive only.

**More parameters still do not help.** D8-84M is last at every budget.

## 3. Secondary 1: ordering and H1–H5

| budget | rank order |
|---|---|
| 8 | R-LN-21M = D8-42M > D4 > G4 > R-LN-42M > D8-84M |
| 16 | R-LN-21M > R-LN-42M > D4 > D8-42M > G4 > D8-84M |
| 32 | R-LN-21M > R-LN-42M > G4 > D8-42M > D4 > D8-84M |

**The two R-LN arms move from the middle to the top two as the budget grows.**

**Paired contrasts:** Science pooled Zahedi's per-seed discordant counts over both training seeds (488 pairs) and applied the exact two-sided McNemar test. This is descriptive; there is no multiplicity correction and no preregistered threshold.

| contrast | @8: b/c, Δ pts, p | @16 | @32 |
|---|---|---|---|
| H1 R-LN-21M − D8-42M | 30/30, 0.0, 1.00 | 41/28, +2.7, 0.15 | 39/31, +1.6, 0.40 |
| H2 R-LN-42M − D8-84M | 31/26, +1.0, 0.60 | 41/30, +2.3, 0.24 | **42/27, +3.1, 0.09** |
| H3 R-LN-42M − D4-42M | 27/32, −1.0, 0.60 | 31/30, +0.2, 1.00 | 34/28, +1.2, 0.53 |
| H4 G4-42M − D4-42M | 24/28, −0.8, 0.68 | 31/38, −1.4, 0.47 | 39/35, +0.8, 0.73 |
| H5 D8-42M − D4-42M | 30/28, +0.4, 0.90 | 32/37, −1.0, 0.63 | 31/30, +0.2, 1.00 |

**Reading:**
- No Valid contrast separates at the 5% level at any budget.
- **H1 and H2 turn positive as the budget grows,** in the direction of the Test results at 8 expansions (H1 +2.7, H2 +3.9 points).
- H2 at 32 (+3.1 points, p = 0.09) is the closest to separation.
- This partly reconciles the Valid/Test disagreement in the pretrained report. On Valid, the recurrent advantage appears only with more search. That fits the larger R-LN gains in §2: R-LN's proposals may be more diverse, so they pay off when the tree is larger. The diversity explanation is a hypothesis, untested here.
- The confirmatory check is Test at 32 (steps 3–4) and seed 42 (step 2).

## 4. Secondary 2: C3 restart portfolio against a single deeper search

| | verified | only this side |
|---|---:|---:|
| single run, 16 expansions (seed 41) | 617 | 92 |
| union of two 8-expansion runs (seeds 41 + 42) | 641 | 116 |

- The portfolio leads in 8 of 12 cells, ties in 2 and trails in 2.
- Lean calls through expansion 16 are not recorded, so the 20% call-matching rule cannot be checked. Per the prereg the comparison is **flagged as not call-matched**.
- With that caveat: at equal expansions, two independent shallow searches found 24 more proofs (+0.8 points) than one search twice as deep. Restarts and diversity are at least as good a use of budget as depth of a single tree.

## 5. What this means for depth (Probe 1) and January

**Exchange rate.** Follow-up A fixes the rate any test-time-depth gain must beat. One doubling of expansions costs 2× inference compute and buys ≈ +4.1 points. A loop setting r multiplies generation FLOPs per expansion by (2 + 2r)/8, so at equal FLOPs it must beat the gain from spending that multiple on expansions:

| r | FLOP multiple per expansion | expansion-equivalent gain to beat |
|---|---:|---:|
| 4 | 1.25 | +1.3 pts |
| 6 | 1.75 | +3.3 pts |
| 8 | 2.25 | +4.8 pts |
| 12 | 3.25 | +7.0 pts |

This assumes the log-linear trend holds past 32 for the r > 3 settings. Probe 1 Part B is read against this table.

**January:**
1. Budget is the strongest lever we have measured. The January prereg should score at ≥ 32 expansions and report anytime curves.
2. R-LN's larger gain with budget, and the H1/H2 drift, make "recurrence × search budget" a better-supported angle than "recurrence × loops".
3. Restart portfolios belong in the search design.

## 6. Pending (prereg order)

1. Step 2, Valid seed 42 (running).
2. Steps 3–4, Test seeds 41/42, each only after the previous step is reported, and stopping at 31 Dec 23:55 CET.
3. After step 2: a two-search-seed Valid summary. The 32-vs-restart comparison still needs 4 seeds and is not extrapolated, per the prereg.
