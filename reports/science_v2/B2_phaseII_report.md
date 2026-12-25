# B2 Phase II: B-samp vs A+x at 10M and 42M (final, 2026-12-25 10:55)

## Verdict: G3 PASS, "scale-robust" (with the pre-declared over-trained-42M label)

**Basis:** frozen B2_phaseII_prereg.md, plus operational note 1 (exact chunked fine-tuning above 20M). The analysis is
scripts/b2_p2_analyze.py, committed before any Phase II outcome was read (50d0f18). Results are in
B2_phaseII_results.json.

**Setup:** 710 dev theorems, 32 expansions, sample seeds 11 and 12, paired by theorem and search seed. 90% CIs from the
two-stage bootstrap (theorems, then training seeds). U = dev symbolic ∪ A0 proofs (174).

| size | seeds | B-samp solves | A+x solves | **Δ by seed** | **Δ pooled, 90% CI** | beyond U pooled, 90% CI | clock cuts |
|---|---|---|---|---|---|---|---|
| 5M (Phase I + replication) | 3 | 147 / 153 / 148 | 137.5 / 136.5 / 132 | +9.5 / +16.5 / +16.0 | **+14.0** [7.3, 20.7] | +3.17 [−0.7, 7.5] | 0% |
| 10M | 2 | 154.5 / 154.5 | 150.5 / 147.0 | +4.0 / +7.5 | **+5.75** [−0.5, 12.0] | +1.0 [−2.75, 5.0] | 0% |
| **42M** | 2 | 154.0 / 157.5 | 136.0 / 152.0 | +18.0 / +5.5 | **+11.75 [1.5, 22.0]** | +3.25 [−2.5, 9.0] | 0% |

**G3 rule** (42M: Δ > 0 and lower 90% bound > −2): +11.75 > 0, and 1.5 > −2. **Scale-robust.**
- The 42M CI also excludes 0.
- **Label (pre-declared, 9a258f2):** the 42M bases were over-trained under the fixed C0 recipe. Final dev NLL per char
  was 0.6238 / 0.6341, against 0.6009 / 0.6053 at 20k steps; the 5M final was about 0.61.
- So this is "B-samp beats exposure-matched A+x on an over-trained 42M base", not a clean 42M scale point.

## Reading

**1. The B-samp effect does not vanish with size.**
- It is positive in all 7 size × seed cells (5M: 3, 10M: 2, 42M: 2).
- Its CI excludes 0 at 5M and at 42M.

**2. The pre-declared "shrinking Δ" hypothesis is not supported.**
- The trend is non-monotonic: +14.0 → +5.75 → +11.75.
- The 10M dip is within noise: the 10M and 42M CIs overlap widely.
- At 32 expansions, search noise alone gives a per-cell SD of about 5 solves.

**3. The 42M A+x arm varies a lot between seeds** (136 vs 152).
- Seed 1 A+x is the weakest 42M cell and drives the +18 seed-1 Δ.
- Without it, Δ would be +5.5 (seed 2), still positive.
- lr selection chose 3e-5 for 42M A+x (59 vs 56 on sel_panel2, a near-tie). That is reported, not re-selected.

**4. A+x solves do not rise with model size here:** 135 (5M), 149 (10M), 144 (42M).
- This is consistent with the over-trained 42M base. It is not a claim about 42M capacity.

**5. Beyond-U gains stay at about +1 to +3** at all sizes. Most of B-samp's gain is on theorems the symbolic tool
or A0 can already reach. That holds at every size, not just 5M.

## Cost

Phase II total **26.93 GPU-h** of the 40 stop (B2_phaseII_ledger.tsv), against an estimate of 23–27. B2 programme
cumulative: about 64.

## Next (as pre-declared): Phase III engineering handoff

- B-samp is the B2 recipe to carry forward. C, B-set, E and the D variants are closed.
- **Recommended follow-ups**, each needing its own preregistration and cost (> 6 GPU-h → owner email first):
  - **(a) on-policy B-samp:** positives collected by the larger model's own search;
  - **(b) a data-scaled 42M recipe** (fewer passes), to remove the over-trained label.
