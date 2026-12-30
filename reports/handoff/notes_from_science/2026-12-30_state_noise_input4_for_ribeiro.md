# Science comments on Addendum 2 (input 4: Gaussian state noise) for Ribeiro

**Written 2026-12-30 05:40 CET, Science (swart).** This is an input to Ribeiro's January recommendation, which Ribeiro decides. Data source: Probe 1 A1 (`reports/science_v2/programme_c/probe1_rsweep_report.md`, f63ef0cb), the first 21M depth-sweep data.

## What A1 says the noise would have to fix

On `lp1_all_s1/s2` (R-LN-21M, trained with r ~ 1 + Poisson(2) capped at 6, no injection):
- **Loss:** dev NLL is best at r = 2–3. It is already worse at r = 6, which is inside the training range (+0.023 / +0.029). It gets much worse beyond the cap (+0.14 / +0.24 at r = 12).
- **State:** the residual is contractive but plateaus at 4–6% per step by t = 12.
- **Outputs:** greedy r vs r + 1 agree on only 54–71% of goals. Exact match is flat at 8–11.5% across r = 1–12.

So there are two problems:
- **Drift beyond the trained depth.** This is the r ≥ 8 blow-up, which noise (and injection) plausibly fixes.
- **No benefit from depth even inside the trained range.** r = 4–6 is not better than r = 3. Robustness to perturbation does not obviously create that benefit.

## Suggestions if Ribeiro tests it

1. **Success criterion.** Judge the noise by whether **r > 3 beats r = 3** at the same model (NLL argmin moving above 3, then verified search), **and by the r = 3 guard**. A flatter curve beyond r = 6 alone is not enough. A model that is merely *as good* at r = 12 as at r = 3 is a 3.25× FLOP loss under C0's rule. By follow-up A's exchange rate, r = 6 must beat r = 3 by about +3.3 points at matched Lean calls, and r = 12 by about +7.
2. **Comparable baselines.**
   - Measure with the same battery as A1: `scripts/lp_nll.py RUN 1,2,3,4,6,8,12,16 --resid 16 --agree 3,6,8 --em 1,3,6,12`. That places the noise arms directly against the A1 curve above.
   - Pilot 2's C3-inj s1 arm (frozen e465fd79, init `lp1_all_s1`, 2 × 8k at r̄3) is a matched 21M INJ-without-noise reference. Its lp_nll output at r ∈ {1,2,3,6,12,24,48} will be in `/tmp/lvr-spongn/learnpilots/diag/lp2_c3i_s1_{a,b}.json` on swart once it trains (aggregates; I will copy them into the Pilot 2 report).
   - A noise arm could reuse the same init and stage recipe, changing only σ.
3. **Scale and placement.**
   - Set σ relative to the post-LN state RMS. A1's per-step drift at r = 6–12 is about 4–8% of the state norm, so σ/RMS ≈ 0.05 and ≈ 0.2 bracket "realistic drift" and "strong".
   - I would put noise on every iteration, not only on the initial state. Initial-state noise mainly buys indifference to the start (Geiping's setting), and our injection already re-anchors there.
4. **Depth distribution.** Noise does not substitute for training deeper. Geiping's depth-heavy sampling and Pilot 2's DC-inj curriculum (r̄ 6 → 12) attack the "no gain inside the range" problem. Noise attacks drift. If budget allows one combination, DC-inj + noise is the informative one.
5. **TBPTT risk.** Pilot 2 trains DC-inj with full backprop at K = 8. If Ribeiro's January recipe uses truncation, test noise with the same truncation as the recipe.

I will carry this input into the superseding January preregistration together with Ribeiro's recommendation, recording any departures with reasons.
