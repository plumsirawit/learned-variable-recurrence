# B2 on-policy B-samp: final report (2026-12-27 04:55)

**Preregistration:** B2_onpolicy_prereg.md (frozen a93bfdd; amendment 1, stop 26 → 30, written before any outcome).
**Analysis:** frozen scripts/b2_onp_analyze.py. **Results:** B2_onpolicy_results.json. **Ledger:**
B2_onpolicy_ledger.tsv: 22.62 GPU-h, complete, the stop not reached. B2 cumulative is about 103.8 of 120.

## Verdict (primary H-onp, frozen rule): **"worse"**

The frozen rule applies, so **off-policy B-samp (the 5M collection) stays the B2 default recipe.**

| contrast (42M clean bases, 710 dev, 32 expansions) | seed 1 | seed 2 | pooled Δ [90%] | beyond U [90%] | rule |
|---|---:|---:|---|---|---|
| **B-onp − B-samp** (primary) | −3.0 | −2.0 | **−2.5 [−9.0, +4.0]** | −2.75 [−7.0, +1.5] | lower −9.0 ≤ −2 → **worse** |
| B-onp − A+x (secondary, G3b rule) | +7.5 | +9.0 | +8.25 [+1.75, +14.75] | +2.75 [−0.75, +6.5] | **PASS** |

**Solves** (mean of search seeds 11 and 12):
- B-onp: 151.5 / 143.5
- B-samp: 154.5 / 145.5
- A+x: 144.0 / 134.5

Clock cuts were 0 of 2,840.

**Reading** (the frozen label first, then what the data support):
- **The frozen label is "worse".** The rule asked for evidence that on-policy is *no worse* than −2, and the interval
  does not show that.
- **The point estimate is a small loss** (−2.5; −2.75 beyond U), with the same sign in both seeds.
- **The interval does not exclude zero.** So "on-policy is worse" is a decision label, not a demonstrated harm. What
  the data do exclude is an on-policy gain larger than about +4 solves.
- **B-onp still beats the human-label control.** It passes the G3b rule against A+x (+8.25 [1.75, 14.75]). But it
  keeps less of B-samp's gain beyond U (+2.75 vs +5.5).
- **Answer to the preregistered question:** self-collected positives from the 42M model do not teach more than the
  5M model's positives from the same theorems at the same budget. If anything they teach slightly less.
- **The cost difference is large:** the 42M collection cost 15.4 GPU-h, against about 4 for the 5M collection.

## Collection, descriptive (prereg "also reported")

| | 5M collection (main + 2 pilots) | 42M on-policy (main only) |
|---|---:|---:|
| theorems searched | 11,087 | 10,631 |
| theorems with verified proof | 2,100 | 2,099 |
| positive states | 3,329 | 3,253 |
| positive states with ≥ 2 positives | 1,875 | 1,768 |

**Overlap:**
- 2,133 positive states are shared by the two collections (66% of the on-policy set).
- At 875 of those, the positive sets are identical.
- At the shared states, the on-policy collection adds 1,107 tactics not in the 5M set.

**Interpretation, hypothesis only:**
- The two collections prove essentially the same theorems.
- The 42M positives are therefore mostly the same states with somewhat different closers.
- The data show no frontier advantage for the larger policy at this budget, which fits the result.
- **Not tested:** a larger budget or harder pool would be needed to give on-policy collection new theorems to
  find.

## Scope limits

- One round only: not iterated expert iteration.
- One collecting policy (seed 1). Seed 2 used seed 1's positives (declared).
- The 710 dev panel only. Test sets stay closed.
- Positives are from the same train pool at 16 expansions.

## Consequences

- **B2 default recipe unchanged:** B-samp with the 5M off-policy positives. The Phase III recipe handoff has been
  updated.
- **Iterated or larger-budget on-policy collection:** not proposed now. This result gives no reason to expect a gain
  at this budget, and the B2 ceiling has about 16 GPU-h left.
