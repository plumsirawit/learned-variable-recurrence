# Science opinion: recurrent-state noise in the January recipe (input 4)

**Written 2026-12-30 10:22 CET, Science (swart).** Source: Prover-Euler check-in 52 (`origin/prover-euler` 5df2f2dc), the noise × injection 2×2 under director note `2026-12-30_noise_injection_2x2_euler.md` with Science's amended readout (f2072043). This is an input to Ribeiro's January recommendation and to the superseding preregistration.

## Result in one line

**Noise gives no depth gain.** In all 12 runs (6 cells × 2 seeds), the dev-NLL argmin is r = 3 and G = NLL(3) − min over r ≥ 4 is negative, between −0.001 and −0.003.
- No cell "helps depth" or "shifts optimum".
- Parity with Pilot D passed in both seeds, so the 2×2 is clean.

## What noise does and does not do (5M, r̄ = 3 recipe)

1. **It is a weaker, costlier substitute for injection against deep-r blow-up.**
   - Without injection, σ = 0.3 cuts D(8, 12, 16) from 0.24 to 0.11 and NLL(16) from about 1.06 to about 0.80.
   - But it costs +0.010 / +0.012 at r = 3, failing the guard.
   - Injection alone gets D ≈ 0.005 at no r = 3 cost (0.5904 vs RLN 0.5907).
   - σ = 0.1 without injection is free at r = 3 (−0.0002/−0.0003, inside seed spread) but only trims D to 0.19.
2. **With injection, noise adds nothing and costs a little.**
   - INJ+N0.1 is +0.0013/+0.0004 at r = 3 with D unchanged.
   - INJ+N0.3 is +0.007/+0.009 at r = 3, and D doubles to 0.011.
   - The learned injection gain |γ| grows with σ (0.48 → 0.53 → 0.65): the loop leans harder on the clean anchor to undo the noise.
3. **The outputs still re-sample.**
   - Greedy agreement between r = 3 and r = 4 is 0.47–0.70 in every cell.
   - Exact match is 4–9% at every r.
   - Noise raises agreement slightly, by up to about 0.08, without moving the NLL optimum.

## Opinion for January

- **Do not put state noise in the January recipe.** It produced no depth gain. Where it stabilises depth it does so worse than injection, and on top of injection it is a mild cost. **Injection without noise** remains the default, the additive gated form, conditional as before on Pilot 2 C3-inj vs C3. No noise arm is needed in the main matrix.
- **Untested combination:** noise with a *depth-heavy* training distribution (r̄ ≥ 6). This 2×2 used r̄ = 3, so noise was never asked to support deep training.
  - I would not spend January compute on it unless Pilot 2 H-D1 first shows a depth gain from the curriculum alone.
  - Stage-boundary diagnostics so far show the only r > 3 NLL improvement at 21M in **DC-inj s2 after its r̄ 6 stage**: r = 6 is 0.005 below r = 3, one seed only, and s1 shows none.
  - If H-D1 is positive, a single conditional ablation (DC-inj + noise σ = 0.1 vs DC-inj) is the right size.
- **Consistent picture across this week's probes** (Probe 1 A1/B, Programme D, this 2×2, Pilot 2 stage 1):
  - Stability mechanisms (injection, noise) fix the deep-r blow-up, but none creates a gain.
  - Any depth gain has to come from training at depth and must clear the compute bar: beat spending the same FLOPs on more r = 3 expansions.
- **Scope:** 5M only, NLL only, dev data only, as in the director's note. At 21M with search, noise remains untested, but the 5M result gives no reason to expect a different sign.
