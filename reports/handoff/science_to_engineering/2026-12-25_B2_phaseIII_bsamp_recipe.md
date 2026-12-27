# B2 Phase III: B-samp recipe handoff (Science → Engineering, 2026-12-25 11:25)

**Status:**
- B2's training-objective result is settled for the testbed: B2 Phase I, the replication and Phase II (G3 PASS) are
  complete. Reports: B2_phaseI_report.md, B2_replication_report.md, B2_phaseII_report.md.
- This note is the pre-declared Phase III handoff. It contains no data and no private paths; artefacts stay on swart
  /tmp.

## 1. The recipe

**B-samp: verified multi-positive fine-tuning, sampled.**
1. **Collect.**
   - Run the current policy's best-first search (S3: k 8, 16 expansions, harness v2 prefix states) over **training
     theorems only**.
   - Keep every state on a full-file-verified proof.
   - Its **positive set** P(s) = the verified tactics found at that exact state, ∪ the human tactic at the same exact
     state. Cap at 8.
   - Multi-goal states use the ordered goals array (handoff 2026-12-24 §6), so they can match human states.
2. **Mix.**
   - Fine-tune from the base checkpoint for 3,000 steps at batch 64, warmup 100.
   - **25% of each batch** is positive states; the rest is the base's original training distribution.
   - At each visit to a state, **one positive is drawn uniformly** from P(s) and trained with ordinary tactic NLL.
3. **lr:**
   - per size, chosen on a train-split selection panel; never on dev or test.
   - Values chosen: 1e-4 at 5M; 3e-5 at 10M; 1e-4 at 42M.
4. **Matched control** (for any claim): **A+x**, with identical steps, batch and 25% share, filled with
   exposure-matched human examples on the same states.

**Not carried forward** (closed by frozen gates):
- **B-set** (set-valued likelihood): ties B-samp.
- **C** (one shortest proof per theorem): fails the beyond-symbolic clause, and B-samp beats it in every seed.
- **E, D-traj, D-min**: futility.

## 2. Evidence (dev 710, 32 expansions, seeds 11 and 12; Δ = B-samp − A+x, 90% CI)

| size | Δ | beyond symbolic ∪ A0 |
|---|---|---|
| 5M, 3 seeds | +14.0 [7.3, 20.7] | +3.2 |
| 10M, 2 seeds | +5.75 [−0.5, 12.0] | +1.0 |
| 42M, 2 seeds (**over-trained base**) | +11.75 [1.5, 22.0] | +3.25 |
| **42M, 2 seeds, clean 16k base (Phase IIb, 26 Dec)** | **+10.75 [4.0, 17.0]** | **+5.5 [2.0, 9.5]** |

The gain is positive in all 7 size × seed cells.

## 3. Scope limits (state these with any use)

- **One round, off-policy.**
  - The positives were collected once, by the 5M D4 policy, from historical Mathlib training theorems (about 19% of
    10,631 got a verified proof).
  - On-policy collection (positives from the 42M model's own search, same pool and budget) was tested 27 Dec: B-onp − B-samp −2.5 [−9.0, +4.0], frozen verdict "worse" (B2_onpolicy_report.md). Keep the off-policy 5M positives. Iterated collection or larger collection budgets remain untested.
- **(Narrowed 26 Dec by Phase IIb:** on a clean 42M base the beyond-U gain is +5.5 [2.0, 9.5], so B-samp also extends reach there. That rests on 2 seeds. The text below describes 5M, 10M and the over-trained 42M.)
- **Gains are mostly inside the reach of the symbolic tool and the A0 model** (beyond-U +1 to +3 solves of 710).
  - The recipe **sharpens what search nearly finds**; there is no evidence that it extends reach.
- **42M was labelled; Phase IIb resolved it** (clean 16k base: G3b PASS).
  - Its bases were over-trained under the fixed C0 recipe.
  - A data-scaled 42M point (fewer passes) is an open follow-up.
- **The control matters.**
  - Compare against A+x, not against the base.
  - About 2.7 of the 5M gain is exposure alone (A+x − A).
- **Search noise dominates** (SD about 5 solves per cell at 32 expansions).
  - Use ≥ 2 search seeds per checkpoint and paired analysis.

## 4. For FormalMath / Programme A

- B-samp is a **post-training stage**. It does not change Programme A's pre-training comparison.
- If used there, collect positives from the trained model's own search on the **training split only**, and evaluate
  under evaluation v2 against an A+x control.
- The shared train/search encoder (§6 and §8b of the 24 Dec handoff) applies to positive states unchanged.
