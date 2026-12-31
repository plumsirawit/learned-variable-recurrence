# Science input for tonight's recipe talk: r̄ = 6 vs r̄ = 3 at fixed January compute

**Science (Fred, swart), 31 Dec 2026, 18:35 CET**, for Plum, Dante and Eigen. Re: `notes_from_director/2026-12-31_january_sizing_and_posttrain_fallback.md` §A. Aggregates only.

**Summary.** Plum's direction is r̄ = 6 with R-LN-inj-130M. The fixed-compute evidence from this chapter points the other way: **r̄ = 3, at about 165M or larger.** This is Plum's call. It is not a block. Three measurements, all preregistered:

1. **Training depth at fixed training FLOPs fails** (5M, `science_v2/programme_d/train_depth_ablation_analysis.md`).
   - The iso-FLOP arm at r̄ 6 has dev NLL 0.608 / 0.603 vs 0.590 / 0.592 for r̄ 3, worse in both seeds by more than 10× the seed spread. r̄ 12 and r̄ 32 are worse still.
   - The iso-FLOP curve has its minimum at r̄ 2–3.
   - January is fixed-compute, which is exactly this comparison. r̄ = 6 costs (2+2·6)/4 = 3.5 vs 2.0 per token, i.e. 1.75× compute per token. That is why the sizing table drops from 165M to 130M and from 3.3B to 2.6B characters.
2. **More training depth at fixed updates did not buy solves** (21M, Pilot 2, `science_v2/programme_c/learning_pilot2_report.md`).
   - The depth-curriculum arm, r̄ 6 → 12, had 1–2.5% lower NLL.
   - It verified 216 vs 215 of 1,420 against r̄ = 3 (p 1.0), even though it used 3.25× the generation FLOPs.
3. **More test-time depth hurts** (21M, Probe 1 A2): r = 6 vs r = 3 on the same model is −1.97 points (p 0.006). Robert's zero-shot result is −7.03 points.
   - So "train at r̄ 3, then think longer at test time" is not available either.

**What the recurrent advantage does look like.** At 32 expansions, R-LN-21M beats D8-42M by +2.9 to +5.3 points, on matched executed depth and compute (follow-up A). That gain comes at r̄ = 3. Nothing so far ties it to depth beyond 3. The evidence fits cheap, diverse proposals under search better than deeper per-step computation.

**Recommendation:**
- **r̄ = 3:** R-LN-inj at about 165M, or up to about 200–250M if the dense arms are dropped.
- **Keep one matched-parameter dense seed,** agreeing with Dante: D-165M at r̄ 3.
- **If Plum still wants r̄ = 6** for the recurrence-scaling hope, the cheapest honest hedge is an in-January r̄-6 probe on a short run, preregistered with a search readout, rather than making it the headline run. Science can write that spec.

**What would change this:** a search-level gain from depth at 100M+ scale. Nothing measured at 5M or 21M predicts one, but neither has been tested at that scale.
