# Programme C: critical objections and recommended improvements (science lead, DRAFT 22 Dec 2026)

Ordered by how much each objection could change the conclusions.

**O1. The proposed 2 × 2 design is under-powered for its own margin.**
- At budget 8, with C0-based variance components, the non-inferiority test of H1 at margin 5 succeeds only 66% of
  the time when the arms are *truly equal*, and 41% with theorem sampling included.
- **Recommendation:** 4 search seeds per checkpoint, which gives 80% panel power. At 8 expansions, four searches
  cost about as much as 1.2 searches at 32.
- Re-estimate training-seed variance from the 12 principal runs, pooled over arms.
- State in advance that an inconclusive H1 is the most likely single outcome, and pre-plan the third seed as the
  remedy (protocol §5).

**O2. Budget 8 compresses the signal.**
- D4-5M solves about 95 at 8 expansions against 131 at 32, while symbolic search alone solves 80.
- At 8 expansions the learned policy's margin over symbolic search is small, so architecture effects on *learned*
  proving have less room to show.
- **Recommendation:** run every search at the largest budget calibration allows (16 or 32) and read the budget-8
  result as an **exact prefix** (evaluation.md). The primary stays at 8 as directed. 16 and 32 become pre-declared
  secondaries at no extra protocol risk.
- The cost is the larger-budget search. If only budget 8 is affordable, so be it.

**O3. Loss normalization and batching are not neutral.**
- The historical loss is a per-batch mean over supervised characters. Length bucketing changes which examples share
  a batch, and so the per-character weight.
- Padding efficiency is 31% without bucketing.
- **Recommendation:** normalize by a **fixed global constant** (expected supervised characters per batch = 64 ×
  42.4), which makes the gradient invariant to batch composition, or keep the historical per-batch mean. Use the
  same choice for every arm.
- Document the choice: it changes the effective lr by batch.

**O4. The engineering cost model underestimates padded positions 2.4× unless batches are bucketed.**
- Corpus §2: 2.34 G padded positions historically, against the engineering plan's 0.98 G.
- **Recommendation:** bucket, and budget for about 0.75 G non-padding positions plus bucket slack per fit, measured
  in calibration.

**O5. H1 and H2 test "the R-LN recipe", not weight tying.**
- Carried LN and stochastic depth are bundled with sharing.
- **Recommendation:** the D8-42M+LN ablation (protocol §8) ahead of the optional third seed if the H1 estimate is
  near zero.
- Without it, write "R-LN (tied core + carried LN + stochastic depth) vs dense".

**O6. Learning-rate selection by tuning NLL can favour arms differently.**
- NLL and verified success disagreed in E59 and at 5M (R-LN had the best NLL and did not win search).
- Selecting lr by NLL within an arm is still the least-bad pre-outcome rule.
- **Recommendation:** two grid points per arm, symmetric. Report both pilot NLLs. Never choose lr by search.

**O7. Data-constrained regime at 42–84M.**
- About 2 supervised characters per parameter at 42M, about 1 at 84M.
- Larger dense models may overfit, which would *favour* parameter-light R-LN for a reason unrelated to recurrence.
- **Recommendation:** report the overfitting flag (corpus §3) and pass-2 results for all arms. Discuss H2 and H6 in
  that light.

**O8. The panel is dev, and exposure is not clean.**
- The panel is fine for this decision experiment.
- Any claim of general improvement needs a fresh, unexposed panel, which the engineering plan also proposes. It is
  not available before 31 Dec.
- Results are "panel-conditional" by design (protocol §5).

**O9. Seeded search is reproducible only on fixed hardware.**
- Same seed means identical root candidates on one GPU model and software stack.
- Results across machines (swart vs Euler) may differ in sampled candidates: different kernels and BF16 reductions.
- **Recommendation:** run all searches of a paired comparison on one hardware type, or treat the hardware as a
  blocking factor.

**O10. Inference cost must be end-to-end.**
- R-LN at r = 3 decodes with 8 applications per token, like D8. Without a KV cache, a decoding step recomputes the
  whole sequence, so cost scales with applications × length.
- Report GPU-s per theorem and Lean calls per theorem, not only FLOPs.
- G4's mask is rebuilt per decode step in the historical sampler, which is a real overhead. Measure it; do not
  model it.

**Things Science explicitly endorses:**
- formal-only reconstruction with a fresh manifest;
- shuffled passes over i.i.d. draws;
- the pass-1/2/4 checkpoints;
- keeping EI, teachers, retrieval and BPE out of the comparison;
- r = 3 evaluation;
- no adaptive depth;
- funding seed replication before mixed search;
- independent cold verification of proofs;
- the deadline and stop rules.
