# Learning Pilot 2, wave 1: H-D1 result (training at depth)

**Science (Fred, swart), 2026-12-31 02:37 CET.**
- **Spec:** `learning_pilot2_depth_spec.md` §6.
- **Analysis:** `scripts/lp_pilot2_analyze.py`, committed in bffe4646 before any Pilot 2 count was looked at. Its output is aggregates only.
- **Coverage assertion:** passed for every run (710 keys, no duplicates, Pilot 1's 23-key fallback set). No clock cuts.

## Primary: H-D1, DC-inj at r = 12 vs C3 at r = 3 (dev panel, verified solves, 2 × 710 pairs)

| | seed 1 | seed 2 | pooled |
|---|---|---|---|
| DC-inj r̄ 6→12, searched at r = 12 | 112 | 104 | 216 / 1,420 (15.2%) |
| C3 (2 × 8,000 updates at r̄ = 3), r = 3 | 106 | 109 | 215 / 1,420 (15.1%) |
| discordant pairs (DC only / C3 only) | 22 / 16 | 21 / 26 | 43 / 42 |
| Δ (points) | +0.85 | −0.70 | **+0.07** |

- **Test:** exact McNemar p = 1.0. Exact 95% CI of Δ: [−1.25, +1.39] points; 231-file cluster bootstrap: [−1.27, +1.41]. The 687 prefix-state keys give the same picture (Δ +0.07).
- **Verdict under the frozen rule: no detectable difference.** The two seeds disagree in sign.
- **Compute:** DC-inj at r = 12 costs about (2 + 2·12)/8 = 3.25× C3's generation FLOPs per token. Measured searcher wall time was 47.1 h against 29.0 h (1.63×), at matched Lean calls (about 100k per run).
- **Descriptive, not tested:** anytime verified at ≤ 4 / 8 / 16 expansions is DC 119 / 154 / 189 against C3 112 / 144 / 179. DC leads a little at small budgets, but at the full 160-call budget the totals are level.

## Mechanism diagnostics (from the training stages; 2,000 dev pairs, 200 for the residual)

| | NLL/char at r = 3 | r = 6 | r = 12 | r = 24 | r = 48 | residual at iteration 20 |
|---|---|---|---|---|---|---|
| DC-inj s1 | 0.767 | 0.755 | 0.756 | 0.757 | 0.757 | 0.0003 |
| DC-inj s2 | 0.762 | 0.752 | 0.755 | 0.755 | 0.755 | 0.0004 |
| C3 s1 | 0.763 | 0.790 | 0.920 | 1.672 | 3.152 | 0.044 (plateau) |
| C3 s2 | 0.775 | 0.802 | 1.019 | 2.483 | 4.777 | 0.060 (plateau) |

The table shows the ALL dev view; the ATOM dev view has the same shape.
- **Training at depth works as intended at the representation level.** The block converges to a fixed point: the residual falls monotonically, and greedy agreement between r and r + 1 is 0.95–0.98 at r ≥ 12. Extra test-time depth is harmless. This is H-D3's "refines", **on the mechanism part only**; the H-D3 search extension was not run.
- **C3 drifts** beyond its training depth.
- **DC's NLL at its search depth** is 0.756 / 0.755 against C3's 0.763 / 0.775 at r = 3, so 1–2.5% lower. **It is already flat from r = 6**: depth beyond about 6 buys nothing even in loss.
- That small likelihood gain **does not translate into verified solves** at matched calls.

## Continued-training check (descriptive)
- C3 against its base (Pilot 1 ALL, r = 3): Δ −0.35 points, p = 0.68.
- The extra 1.07 in-sample passes are neutral for search. The overfitting caveat (spec §9.8) therefore does not explain the null.

## Reading for January (scope: 21M, ALL view, continued training, dev panel, 160 calls)
- **At this scale, training the recurrent core at r̄ = 12 buys no solves over r̄ = 3, and costs 3.25× generation compute.** On this evidence the January R-LN-inj-100M should keep a **small r̄** (≈ 3).
- **What depth training does buy is stability**: the model can be run at any r without degrading. That matters only if a later design wants variable test-time depth. In this testbed, test-time depth showed no solve value.
- **Caveats:**
  - one scale (21M) and two seeds;
  - the CI excludes a gain larger than about +1.4 points, but not a small one;
  - continued from overfit bases;
  - a 100M model may use depth differently. Prover-Euler's training-depth ablation is the direct check at January settings.

## Still to come in this pilot (wave 2, then Probe 1 A2; the queue resumes automatically)
- **Stabilizer separation:** C3-inj vs C3 at r = 3, seed 1.
- **DC-inj s1 at r = 3:** does depth training hurt or help shallow use?
- **Probe 1 A2:** Pilot 1 ALL searched at r = 6 vs r = 3, two seeds.

The full Pilot 2 report follows after A2, at about 09:00.
