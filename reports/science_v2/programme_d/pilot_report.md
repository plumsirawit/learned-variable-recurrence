# Programme D 5M Lean pilot: results (2026-12-24 03:26)

**References:**
- Preregistration: pilot_prereg.md (frozen; owner lifted the limits on 23 Dec).
- Data: pilot_results.json. Code: scripts/pd_tacgen.py, pd_depth.py, pd_pilot_chain.sh.

**Data:** dev only (the trainer's 2,000-example dev subsample). All test sets closed.

**Cost:** 4.38 GPU-h of the 14 stop: training 2 × 2.15, sweep 0.07.

## Verdict: G-D1 FUTILITY for momentum (family A). Input injection, the prior-art control, nearly removes depth degradation

Dev NLL per character at test depth r (training r̄ = 3):

| arm, seed | r = 1 | 2 | 3 | 4 | 6 | 8 | 12 | 16 | **primary** mean D(8, 12, 16) |
|---|---|---|---|---|---|---|---|---|---:|
| RLN s1 | .6384 | .5978 | .5923 | .5954 | .6144 | .6486 | .7797 | 1.0370 | **0.2295** |
| RLN s2 | .6311 | .5922 | .5882 | .5913 | .6089 | .6417 | .7763 | 1.0607 | **0.2380** |
| MOM s1 | .6321 | .5913 | .5861 | .5889 | .6037 | .6337 | .7779 | 1.1607 | **0.2713** |
| MOM s2 | .6299 | .5901 | .5850 | .5881 | .6043 | .6359 | .7821 | 1.1567 | **0.2732** |
| INJ s1 | .6300 | .5945 | .5911 | .5921 | .5946 | .5954 | .5957 | .5959 | **0.0046** |
| INJ s2 | .6256 | .5939 | .5904 | .5913 | .5936 | .5945 | .5949 | .5949 | **0.0044** |

**Frozen rules:**

| rule | result | holds? |
|---|---|---|
| H-D2 guard: MOM NLL(3) ≤ RLN + 0.005, both seeds | −0.0061 / −0.0032: MOM is *better* at r = 3 | yes |
| H-D1: MOM primary < RLN, both seeds | 0.2713 vs 0.2295, 0.2732 vs 0.2380: **worse** (×1.18, ×1.15) | **no** |
| G-D1 (go to search): guard, and MOM ≤ 0.5 × RLN and ≤ 0.5 × INJ, both seeds | MOM/RLN 1.18, 1.15; MOM/INJ about 60 | **no** |
| **G-D1 futility:** MOM primary ≥ RLN in either seed | both seeds | **FUTILITY. Family A stops; no search.** |
| stability stop (\|α\| > 1.5, non-finite values) | α = −0.554 / −0.540, finite | not triggered |
| INJ vs RLN, same rules (reported secondary) | guard +0.0012 / +0.0022 (≤ 0.005); primary ratio 0.020 / 0.019 (≤ 0.5) | would pass G-D1 as a treated arm |

## Mechanism (diagnostics at r = 16, tactic positions, 200 examples)

| | relative step at pass t = 1, 4, 8, 16 | turning cosine at t = 8, 16 | pre-LN norm at t = 1 → 16 | learned parameter |
|---|---|---|---|---|
| RLN | .86, .14, .08, .07 | .96, .98 | 52 → 34 | |
| MOM | .89, .14, .07, .07 | .82, .93 | 53 → 37 | α ≈ −0.55 |
| INJ | .70, .05, .006, **.000** | .93, .97 | 93 → 76 | \|γ\| ≈ 0.48 |

**MOM:**
- It learns **negative α**: damping, the sign P-A1 predicted.
- Damping lowers the turning cosine, making the trajectory less straight, but it does **not** shrink the per-pass
  step at depth.
- The drift continues and NLL at r = 16 is worse.
- P-A1 was conditional on H-D1, so the mechanism claim is moot. The data show damping without depth robustness.
- MOM's small ordinary-depth gain (0.003–0.006 nats per character, both seeds) is real but below any threshold that
  would change a recipe.

**INJ:**
- The carried state **converges to a fixed point**: relative step 0.006 at t = 8 and 0.000 at t = 16. The NLL is
  flat from r = 6 to r = 16.
- This contrasts with Lean stage 1, where R and R-LN had no fixed point and rotated about 4° per iteration.
- With a learned anchor of |γ| ≈ 0.5 on the prelude output, the iteration becomes a contraction around the input.
- But depth brings **no gain**: the best NLL is at r = 3 to 4, about equal to RLN's.
- So injection buys safety at any depth, not test-time improvement.

## Consequences

1. **Family A (momentum) is closed** per the preregistration. No search runs.
2. **Input injection is the positive finding**, as the prior-art control. Literature §1 already predicts that
   anchoring stabilises depth. This replicates it at 5M on Lean tactics, paired, in both seeds.
   - It is a cheap stabiliser (d extra parameters) for any future recurrent design where depth at test time can
     differ from training.
   - It is **not** evidence for test-time depth scaling.
3. **Not run:** an INJ verified-search check (r = 3 non-inferiority, r = 6 vs RLN r = 6).
   - The old R-LN searches used a clock-limited, unseeded protocol, so they cannot be reused.
   - A paired check would cost about 15–18 GPU-h (R-LN decoding at r = 3 and 6, 16 searches at 32 expansions).
     That exceeds the remaining pilot budget, and its expected information is low, because the NLL already predicts
     the outcome: robustness without gain.
   - Science does not propose it now. B2 Phase II has the higher expected value per GPU-hour.
4. **Next in the Programme D roadmap:** families C or E. Any pilot needs a new frozen preregistration, and it is not
   started here.
