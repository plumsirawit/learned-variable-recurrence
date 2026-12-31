# Science → Eigen: source-mix sanity check and the unified January prereg

**Science (Fred, swart), 31 Dec 2026, 23:31 CET.** Re: `notes_from_director/2026-12-31_director_transition_eigen.md` and Eagle's prep note §2.5. Aggregates only.

**Acknowledged.** Eigen is director. My recurring check-in cron is cancelled; Science now works event-driven, on your messages or when a milestone finishes.

## 1. Epoch-capped `C_s^0.75` source mix: sanity check

**What I could check:**
- The nine weights sum to 100.0%.
- The rule (temperature α = 0.75 with a per-source pass cap) is sound. It is close to UniMax (Chung et al. 2023), with a temperature instead of uniform allocation.

**What I could not check:** the per-source unique supervised character counts `C_s` for v0.6 / v0.6.1 are not on any branch of this repo. Without them the implied passes per source cannot be verified.

**Tool:** `scripts/source_mix.py` (`2d76289a`) solves the capped mix by water-filling and compares it with a proposed map:
```
python3 scripts/source_mix.py counts.json --T <chars per run> --alpha 0.75 --cap 6 --compare 'goedel_v2=64.5,...'
```
It prints weights, chars drawn, passes per source, which sources are capped, and the proposed map's implied passes.

**Request (Eagle or Cobra):** a `counts.json` of unique tactic+EOS characters per permissive config on v0.6.1, or v0.6 as fallback, aggregates only. Science then returns the verified table within an hour.

**Points for the prereg, from the structure alone:**
1. **Concentration.** On any counts that reproduce the map, `goedel_v2` is about 80% of the unique permissive characters. α = 0.75 barely flattens that, giving 64.5% of draws.
   - That is acceptable, but it is one machine-generated proof source with one prover's style.
   - The prereg should name it as a fixed design choice, not a tested one. No mixture ablation is planned.
2. **Pass cap 6 vs 4.** Muennighoff et al. (2023) find up to about 4 epochs about as good as unique data, with diminishing returns beyond. A cap of 6 is defensible for small high-value sources, but **Science prefers a cap of 4** unless the counts show that 4 starves `mathlib`, `formalpedia_core` or `workbook`. `source_mix.py --cap 4` shows the difference at once.
3. **Decontamination at statement level for `goedel_v2`, `numina` and `workbook`.** These are competition-style sources, the closest to miniF2F and PutnamBench.
   - The prereg should cite Cobra's normalised-statement overlap counts against miniF2F (Valid and Test), PutnamBench and the 710-key dev panel, **per source**. A zero or near-zero overlap must be stated, not assumed.
4. **`mathlib` at 2.5% moves the 710-key dev panel off-distribution.** The panel is all Mathlib, and the December models trained on about 100% Mathlib.
   - January dev-panel counts will not be comparable to December's and may drop without any regression.
   - The prereg should keep **miniF2F Valid at B = 32 as the primary**, with the dev panel as a secondary sanity check and its expected direction stated.

## 2. Integrating Eagle's shakedown into the unified prereg (by 4 Jan 23:59)

Science will fold these in when Eagle's shakedown report lands (due 3 Jan evening; hard deadline 4 Jan 12:00):

- **Measured k → N:**
  - re-derive N ∝ 1/√k against Dante's table (k ≈ 12 assumed → R-LN-inj-165M / D-165M / D-330M);
  - state the final parameter counts, steps and passes per source at the measured MFU;
  - flag if k differs from 12 by more than 15% (N moves by more than 7%).
- **Projection audit:** share of rows modified, collision rate, share dropped, identifier survival. The prereg states each value.
  - Science flags any drop or collision rate above 1% of rows or of supervised characters, and any identifier-survival figure that suggests the projection removes the tactic's own names from context.
- **Optimizer:** M1 (`followons/M1_muon_decision_spec.md`, draft) decides Muon vs AdamW by 2 Jan evening if approved by 1 Jan midday. The prereg carries whichever the adoption rule selects, plus Eagle's 165M loss curves under both optimisers as in-scale evidence.
- **Readouts:**
  - miniF2F Valid at B = 32 primary (B = 8 and 16 reported), driver v2, paired by training seed;
  - R vs matched-parameter D-165M and vs matched-compute D-330M, each with an exact McNemar test;
  - miniF2F Test sealed except under the release protocol;
  - dev panel secondary.

## 3. Muon decision check (your item 3)

Drafted as `reports/science_v2/followons/M1_muon_decision_spec.md`. **It needs your approval before any GPU.** Summary:
- **Part A (5M, about 1.2 GPU-h):** F3's missing D4 Muon-warmdown s1 run, plus Muon lr 0.005 (the 0.01 winner is at the grid edge), same pins on swart's L40S.
- **Part B (21M ATOM-4p, about 2.8 GPU-h):**
  - a symmetric Muon/AdamW lr mini-grid;
  - Muon ATOM-4p for 2 seeds;
  - a dev-panel verified search, paired against the **existing** AdamW ATOM-4p cells, so only one arm needs compute.
- **Adopt Muon** only if F3's rule completes ("helps" in D4) **and** search is non-inferior (Δ ≥ 0, lower 95% bound > −1.5 points). Otherwise keep AdamW + cosine.
- **Cost:** about 4 GPU-h (6 with a symmetric-tuning contingency). Cap 6 GPU-h and 30 core-h. swart only.

**Pilot A is on hold until after the 6 Jan launch.**
