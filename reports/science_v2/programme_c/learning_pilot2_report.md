# Learning Pilot 2 (training at depth) + Probe 1 A2 (test-time depth): final report

**Science (Fred, swart), 2026-12-31 07:22 CET.**
- **Specs:** `learning_pilot2_depth_spec.md`, `probe1_rsweep_spec.md`.
- **Analysis:** `scripts/lp_pilot2_analyze.py` (bffe4646), committed before any search count was looked at. Its output is aggregates only.
- **Details:** `learning_pilot2_wave1_result.md` (waves 1 and 2) and `probe1_rsweep_report.md` Part A2.
- **Checks:** the coverage assertion passed for all 8 new runs (710 keys, 23 fallbacks), with zero clock cuts.

## Results (R-LN-21M, 710-theorem dev panel, verified, 160 Lean calls, matched protocol)

| question | contrast | Δ (points) | exact p | 95% CI | verdict |
|---|---|---|---|---|---|
| **H-D1 (primary):** does training at depth help? | DC-inj r̄ 6→12 at r = 12 vs C3 at r = 3 (2 seeds) | +0.07 | 1.0 | [−1.25, +1.39] | **no detectable difference** |
| **A2:** does test-time depth help? | Pilot 1 ALL at r = 6 vs r = 3 (2 seeds) | **−1.97** | **0.006** | [−3.26, −0.56] | **hurts (both seeds)** |
| injection alone | C3-inj vs C3, r = 3 (s1) | −0.56 | 0.68 | [−2.60, +1.54] | none (descriptive) |
| shallow use of a depth-trained model | DC-inj at r = 3 vs r = 12 (s1) | −1.13 | 0.26 | [−2.78, +0.71] | none (descriptive) |
| | DC-inj at r = 3 vs C3 (s1) | −0.28 | 0.88 | [−2.17, +1.65] | none (descriptive) |
| continued training | C3 vs its base, Pilot 1 ALL (2 seeds) | −0.35 | 0.68 | [−1.74, +1.05] | neutral (descriptive) |

## Mechanism
- **Training at depth makes the recurrence converge:** DC-inj residual about 3e-4 at iteration 20, and NLL flat from r = 6 to 48.
- **Without it, the recurrence re-samples rather than refines.** The Pilot 1 ALL and C3 residual plateaus at 4–6%, and their NLL rises past r about 3–6.
- **Neither property moves verified solves upward at this scale:**
  - the convergent model ties the shallow one;
  - the non-convergent model loses solves when run deeper;
  - **lower NLL does not predict more solves** (C3-inj has the best NLL and the fewest solves).

## Implications for January (R-LN-inj-100M)
1. **Keep r̄ small (about 3) for training and inference.** Depth training costs about 3.25× generation FLOPs for no solve gain here, and running a shallow-trained model deeper costs about 2 points.
2. **Do not plan test-time depth scaling as a lever** for the January model, unless Eagle's training-depth ablation at January settings shows a gain.
3. **Validate on search, not on loss.** Arm selection by dev NLL would have picked C3-inj, which has the fewest solves.

**Scope:** one scale (21M), the ALL view, continued training from bases that had overfit (neutral here), the dev panel at 160 calls, and two seeds for the primary and A2. **What it does not show:** that depth cannot help at 100M or larger budgets, or with a training objective aimed at depth-refinement (for example progressive loss; DC-prog was not run).

## Cost

| | GPU-h | core-h | cap |
|---|---|---|---|
| Pilot 2 (training + both waves) | 14.48 | 52.3 (search) | 20 GPU-h / 100 core-h |
| Probe 1 A2 | 2.63 | 15.3 | inside Probe 1 Part A (6 GPU-h / 30 core-h, with A1 at 0.78) |

Not run, as recorded:
- the H-D3 search extension (needed a cap raise that was not requested);
- the A2 cells beyond the two r = 6 cells.
