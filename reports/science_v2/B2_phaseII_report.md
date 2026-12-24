# B2 Phase II: B-samp vs A+x at 10M and 42M (interim, 2026-12-24 23:55)

**Status:** 10M complete; 42M evaluations running. No G3 verdict yet.

**Basis:** frozen B2_phaseII_prereg.md and the analysis script scripts/b2_p2_analyze.py, committed before any Phase II
outcome was read (50d0f18).

**Setup:** 710 dev theorems, 32 expansions, sample seeds 11 and 12, paired by theorem and search seed. 90% CIs from the
two-stage bootstrap. U = dev symbolic ∪ A0 proofs.

## 10M (complete; reported, no gate)

| | seed 1 | seed 2 | pooled | 90% CI |
|---|---:|---:|---:|---|
| B-samp solves | 154.5 | 154.5 | | |
| A+x solves | 150.5 | 147.0 | | |
| **Δ (B-samp − A+x)** | +4.0 | +7.5 | **+5.75** | [−0.5, 12.0] |
| Δ beyond U | +0.5 | +1.5 | +1.0 | [−2.75, 5.0] |

Clock cuts: 0.0% in both arms (target ≤ 5%), so the 1,800 s clock is non-binding.

## Trend so far (descriptive)

| size | Δ pooled | 90% CI | beyond U | A+x solves (mean) |
|---|---:|---|---:|---:|
| 5M (3 seeds; Phase I + replication) | +14.0 | [7.3, 20.7] | +3.17 | 135.3 |
| 10M (2 seeds) | +5.75 | [−0.5, 12.0] | +1.0 | 148.8 |
| 42M | pending | | | |

**Reading** (pre-declared in the preregistration):
- The B-samp gain shrinks as the control gets stronger. That is the pattern expected if B-samp's off-policy positives
  (collected by the 5M policy) mostly teach what a larger base already nearly finds.
- At 10M the gain is still positive in both seeds, but its CI includes 0.
- The 42M gate (Δ > 0 and lower bound > −2) is decided only on complete 42M data, with the pre-declared over-trained
  base label.

## Cost

Phase II cumulative **16.00 of 40 GPU-h** (B2_phaseII_ledger.tsv).

**Stop-rule check after the first ticket containing a 42M evaluation:**
- That ticket took 3.09 GPU-h, with one 42M run alongside two 10M runs.
- Remaining: 7 42M runs, two per ticket, so 4 tickets at about 3–3.5 GPU-h each, about 13–14 GPU-h.
- Projected total about 30 ≤ 40, so the 42M evaluations continue to both seeds.
