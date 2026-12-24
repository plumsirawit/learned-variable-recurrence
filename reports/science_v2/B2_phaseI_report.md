# B2 Phase I: final results (2026-12-24 07:25)

**References:**
- Preregistration: B2_phaseI_prereg.md (frozen; amendments 1–2 and an operational note).
- Analysis: scripts/b2_phase1_analyze.py. Data: B2_phaseI_results.json. Replication: B2_replication_report.md.

**Data:** 710 dev theorems, harness v2, S3 k 8, **32 expansions**, sample seeds 11 and 12, training seeds 1 and 2.
All test sets closed.
- Symbolic control: 80. Union U (symbolic ∪ any A0 proof): 174.

**Cost:**
- Phase I evaluations: 13 tickets.
- B2 cumulative 32.90 GPU-h (including collection, fine-tunes, selection, replication and the KV check), under the
  35.90 Phase I stop.

## Results (Δ = mean over 2 training × 2 search seeds; two-stage 90% CI)

| arm | what it adds | solves s1 / s2 | control | Δ (s1 / s2) | 90% CI | beyond-U Δ | gained / lost | G1 |
|---|---|---|---|---|---|---:|---|---|
| A0 | (base D4, no fine-tune) | 127.5 / 132.0 | | | | | | |
| A | human pairs, 3k more steps | 133.5 / 135.0 | A0 | +4.5 (+6.0 / +3.0) | [−1.5, 11.0] | (+6.5)ᵃ | 31.5 / 25.0 | reported |
| A+x | + exposure on collected states (human targets) | 137.5 / 136.5 | A | +2.75 (+4.0 / +1.5) | [−3.5, 9.0] | +1.25 | 28.0 / 23.5 | unresolved |
| **B-samp** | + verified multi-positives, sampled | **147.0 / 153.0** | A+x | **+13.0** (+9.5 / +16.5) | **[5.0, 21.3]** | +4.0 | 36.5 / 15.5 | **PROMOTE → G2 PASS** |
| B-set | same labels, set-valued loss | 151.0 / 150.5 | B-samp | +0.75 (+4.0 / −2.5) | [−6.5, 8.0] | +0.5 | 26.0 / 24.0 | unresolved → not promoted |
| **C** | + EI: shortest verified proof | **145.5 / 147.5** | A+x | **+9.5** (+8.0 / +11.0) | **[3.0, 16.0]** | +3.0 | 33.0 / 19.5 | **PROMOTE** (replication pending) |
| C-nosym | EI restricted to non-symbolic theorems | 151.5 / 141.0 | A+x | +9.25 (+14.0 / +4.5) | [0.5, 18.5] | +0.5 | 36.5 / 25.0 | unresolved |
| E | + applicability head | 142.0 / 129.0 | A | +1.25 (+8.5 / −6.0) | [−9.5, 12.0] | −0.5 | 24.5 / 24.0 | FUTILITY |
| D-traj | + value head (trajectory distance) | 129.0 / 131.0 | A | −4.25 (−4.5 / −4.0) | [−10.0, 1.5] | −1.25 | 22.5 / 28.5 | FUTILITY |
| D-min | + value head (minimum distance) | 132.5 / 130.5 | A | −2.75 (−1.0 / −4.5) | [−8.75, 3.5] | −1.25 | 21.0 / 26.0 | FUTILITY |

ᵃ A's beyond-U against A0 is positive by construction, because U contains every A0 proof. It is not interpretable.

## What Phase I shows

1. **Verified search data is what helps.** Both arms that add verified proofs from search promote:
   - B-samp, multiple verified alternatives per state;
   - C, the shortest verified proof.
   - Both beat an exposure-matched control by about 10–13 solves of 710.
   - B-samp replicated on a third seed: +14.0 pooled, seed 3 +16.0.
2. **Most of that gain is inside U.**
   - Beyond the symbolic ∪ A0 union, the gains are +3 to +4 with intervals touching 0.
   - The policies learn to find, more reliably, proofs that automation or the base policy could already reach.
     This matches P2's "learning when to call automation" and Track D's E46/E58.
   - C-nosym, which removes symbolic-solvable theorems from C's data, keeps a similar total Δ but only +0.5 beyond U.
     So excluding symbolic theorems from the data does not move the gain outside U.
3. **The objective form does not matter on identical labels.** Set-valued and sampled losses tie (B-set − B-samp
   −1.3 pooled over 3 seeds).
4. **Auxiliary heads hurt or do nothing** at 5M with λ 0.1:
   - applicability (E): seeds disagree;
   - both value targets (D-traj, D-min): negative in every seed.
   - The heads share the trunk, and the auxiliary loss seems to cost policy quality. Their search-time use was not
     tested; Phase I used them only as training signals.
5. **Exposure alone** (A+x − A) is worth about +2.7 (3 seeds). This is why every data arm needed the A+x control.

## Next

- **C replication** (addendum 1): fine-tune done; evaluations queued.
- **Phase II** (B-samp at 10M and 42M): running; the 42M bases are training.
- **Phase III** (engineering handoff): after G3.
