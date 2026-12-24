# B2 replication (training seed 3): results (2026-12-24 05:25)

**References:**
- Preregistration: B2_replication_prereg.md (frozen).
- Analysis: scripts/b2_rep_analyze.py, committed 73d50e1 before any seed-3 outcome was read.
- Data: B2_replication_results.json.

**Data:** dev only (710 theorems, harness v2, 32 expansions, sample seeds 11 and 12). All test sets closed.

**Cost** (b2r-* tickets): 0.48 (base) + 0.34 (fine-tunes) + 1.22 + 1.12 + 0.74 (evaluations) = **3.90 GPU-h**,
under the 5.4 estimate and the 10 stop.

## Verdict: B-samp PASSES G2. B-set is not promoted

Solves per training seed (mean over 2 search seeds):

| arm | s1 | s2 | s3 |
|---|---:|---:|---:|
| A | 133.5 | 135.0 | 129.5 |
| A+x | 137.5 | 136.5 | 132.0 |
| B-samp | 147.0 | 153.0 | 148.0 |
| B-set | 151.0 | 150.5 | 142.5 |

| comparison | Δ by seed (s1 / s2 / s3) | pooled Δ, 90% CI | beyond-U by seed | pooled beyond-U, 90% CI | rule | verdict |
|---|---|---|---|---|---|---|
| **B-samp − A+x** | +9.5 / +16.5 / **+16.0** | **+14.0** [7.3, 20.7] | +1.5 / +6.5 / +1.5 | **+3.17** [−0.7, 7.2] | seed-3 Δ > 0, pooled ≥ +4, beyond ≥ +2 | **PASS** |
| B-set − B-samp | +4.0 / −2.5 / −5.5 | −1.33 [−7.5, 5.0] | +1.5 / −0.5 / −1.5 | −0.17 | seed-3 > 0 and pooled ≥ +4 | not promoted |
| A+x − A (reported) | +4.0 / +1.5 / +2.5 | +2.67 [−2.8, 8.2] | 0 / +2.5 / +2.5 | +1.67 | none | exposure effect: small, positive |

**Reading:**
- **Sampled multiple-positive targets are robust:**
  - +14 solves on 710 over an exposure-matched control;
  - the largest effect is in the new seed;
  - the 90% interval excludes 0.
- **But most of the gain lies inside the union U** (dev symbolic ∪ A0 proofs).
  - Beyond U the pooled gain is +3.2, with an interval that touches 0.
  - So a large part of B-samp's effect is learning to propose what automation or the base policy could already
    find, more reliably. A smaller part is new coverage.
- **The set-valued objective (B-set)** adds nothing over sampling on identical labels.
- **Extra exposure alone (A+x)** is worth about +2.7.

## Next (per the B2 plan §5)

- B-samp enters **Phase II** (scale relevance, ≤ 40 GPU-h, gate G3).
- C (G1 PROMOTE, +9.5 vs A+x) was not in this frozen replication. It needs its own seed-3 replication before
  Phase II.
- The Phase II preregistration will be frozen before any Phase II run. The owner is emailed first, since it is more
  than 6 GPU-h.

## Addendum 1: arm C on seed 3 (2026-12-24 11:25)

**Basis:** frozen addendum 1 (G2-C). The analysis is the frozen b2_rep_analyze.py, with C added to the arm list and
the addendum's comparisons; results in B2_replication_C_results.json.

**Cost:** 0.08 (fine-tune) + 0.76 (evaluations) = 0.84 GPU-h. All b2r-* tickets together: 4.74 of the 10 stop.

| comparison | Δ by seed (s1 / s2 / s3) | pooled Δ, 90% CI | beyond-U by seed | pooled beyond-U, 90% CI | verdict |
|---|---|---|---|---|---|
| **C − A+x** | +8.0 / +11.0 / **+5.5** | **+8.17** [2.3, 14.0] | +4.5 / +1.5 / −1.5 | **+1.5** [−2.3, 5.2] | **FAIL** (beyond-U +1.5 < +2) |
| C − B-samp (reported) | −1.5 / −5.5 / −10.5 | −5.83 [−11.8, 0.3] | +3.0 / −5.0 / −3.0 | −1.67 | |

**Reading:**
- C (shortest verified proof per theorem) **replicates in total solves**: positive in all 3 seeds, CI above 0.
- It **fails G2 on its beyond-symbolic clause**: its gain is almost all inside the symbolic ∪ A0 union.
- B-samp (all verified alternatives per state, sampled) beats C in every seed, by about 6 solves pooled.
- So multiple verified positives per state are a better use of the same search data than one shortest proof per
  theorem.
- **C does not enter Phase II.**
