# B2 Phase IIb: B-samp vs A+x on a data-scaled 42M base (final, 2026-12-26 05:25)

## Verdict: G3b PASS, "scale-robust (clean base)". The over-trained label is removed

**Basis:**
- Frozen B2_phaseIIb_prereg.md (62d36ad), with Phase II's operational note 1 (exact chunked fine-tuning).
- Analysis: scripts/b2_p2b_analyze.py, committed with the preregistration before any run. Results in
  B2_phaseIIb_results.json.

**Setup:** 710 dev theorems, 32 expansions, sample seeds 11 and 12, paired by theorem and search seed. 90% CIs from the
two-stage bootstrap. U = dev symbolic ∪ A0 proofs (174).

**Base:** D8-42M, 16,000 steps (about 2.0 passes).

| seed | dev NLL per char at 5k / 10k / 15k / 16k | over-trained? |
|---|---|---|
| 1 | .7255 / .6267 / .5954 / **.5963** | no (+0.0009 above min) |
| 2 | .7304 / .6324 / .6035 / **.6053** | no (+0.0018 above min) |

Both are below the 0.01 threshold. These are the best dev NLLs of any B2 base.

| | seeds | B-samp solves | A+x solves | **Δ by seed** | **Δ pooled, 90% CI** | beyond U, 90% CI | clock cuts |
|---|---|---|---|---|---|---|---|
| **42M clean (16k)** | 2 | 154.5 / 145.5 | 144.0 / 134.5 | **+10.5 / +11.0** | **+10.75 [4.0, 17.0]** | **+5.5 [2.0, 9.5]** | 0% |
| 42M over-trained (30k; Phase II) | 2 | 154.0 / 157.5 | 136.0 / 152.0 | +18.0 / +5.5 | +11.75 [1.5, 22.0] | +3.25 [−2.5, 9.0] | 0% |
| 10M (Phase II) | 2 | | | +4.0 / +7.5 | +5.75 [−0.5, 12.0] | +1.0 [−2.75, 5.0] | 0% |
| 5M (Phase I + replication) | 3 | | | +9.5 / +16.5 / +16.0 | +14.0 [7.3, 20.7] | +3.17 [−0.7, 7.5] | 0% |

**G3b** (Δ > 0 and lower 90% bound > −2): +10.75, lower bound 4.0. **Scale-robust on a clean 42M base.**

## Reading

**1. B-samp's 42M gain is not an artefact of over-training.**
- On the clean base it is +10.75, about equal to the over-trained +11.75, with a much tighter CI.
- The two seeds agree (+10.5, +11.0). In Phase II they were +18.0 and +5.5.

**2. First beyond-U interval that excludes 0.**
- +5.5 [2.0, 9.5] solves on theorems neither the symbolic tool nor A0 proves.
- At 5M, 10M and over-trained 42M the beyond-U intervals included 0.
- So on a clean 42M base, B-samp **extends reach**, not only sharpening near-misses. The scope limit "gains mostly
  inside U" in the Phase III handoff is narrowed accordingly (two seeds; to be replicated).

**3. Better dev NLL did not give more solves.**
- Clean A+x averages 139.3 solves, against 144.0 for over-trained A+x; B-samp 150.0 against 155.8.
- The differences are within training-seed and search noise. They are consistent with the moderate NLL-to-solve
  correlation and with the selection panel's earlier hint.
- Base dev NLL is diagnostic only, as pre-declared.

**4. Across all 9 size × seed cells** (5M ×3, 10M ×2, 42M ×2 over-trained, 42M ×2 clean), B-samp − A+x > 0.

## Cost

- Phase IIb **17.07 GPU-h** of the 22 stop (estimate 17).
- B2 programme cumulative about 81 of 120.

## Next

- Update the Phase III handoff (scope limit 2 narrowed; clean 42M evidence added).
- The open B2 follow-up is **on-policy B-samp**: positives collected by the clean 42M policy's own search. It is now
  possible on this base. It needs its own preregistration and an owner email (more than 6 GPU-h).
