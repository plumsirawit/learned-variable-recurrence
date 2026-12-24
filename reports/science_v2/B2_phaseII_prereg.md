# B2 Phase II: scale relevance of B-samp (FROZEN 2026-12-24 05:56)

**Basis:** B2_plan.md §5 (≤ 40 GPU-h, only for arms passing G2). B-samp passed G2 (+14.0 pooled over 3 seeds,
B2_replication_report.md). C enters only if it passes its own replication (addendum 1), via a later amendment.
- Dev only: 710 theorems for evaluation; train-split selection panel. All test sets closed.
- **Hard stop:** b2p2-* tickets ≤ **40 GPU-h**. Estimated 25–30.
- The owner is emailed before start (more than 6 GPU-h).

## Question

Does B-samp's advantage over the exposure-matched control A+x persist, shrink or grow with model size?

## Design change from the plan, stated before any Phase II outcome

The plan says "from-scratch training with the winning objective". **Phase II instead applies the replicated
fine-tune recipe at each size.**

**Reason:** B-samp's signal is 1,875 multi-positive states.
- The Phase I recipe draws them 48k times (3,000 steps × 64 × 25%), about 26 passes.
- A from-scratch run of 30k steps at the same 25% would draw them about 480k times, about 256 passes. That is a
  different (memorisation) regime.
- An exposure-matched from-scratch mix (about 2.5%) would be a new, untested recipe.

**Consequence:** the from-scratch question is deferred and reported as not tested.

## Sizes, bases and arms

| size | architecture | base (human-only, C0 recipe) | seeds |
|---|---|---|---|
| 5M | D4 (d 320) | sv2c0_D4_lr0.001_s{1,2,3} | Phase I and replication results reused unchanged |
| 10M | D8 (d 320, L 8) | sv2c0_D8_lr0.003_s{1,2} (C0's selected lr) | 2 |
| 42M | D8 (d 640, h 10, FFN 2816, L 8) = Programme C's D8-42M shape | **new:** b2p2_D8w640_s{1,2}, 30k steps, bs 64, lr 6e-4, warmup 1,000, cosine, micro-batched (apps_per_mb 2), historical vocabulary | 2 |

- The 42M lr (6e-4) is fixed without a pilot. It is shared by both arms, so it cannot favour either. The base's dev
  NLL is reported.
- **Arms at each new size:**
  - A+x: the exposure control, axh at 25%;
  - B-samp: pos at 25%, sampled, max_pos 8.
  - Both use exactly the Phase I fine-tune recipe: 3,000 steps, bs 64, warmup 100, cosine, the same files.
- **lr:**
  - symmetric grid {3e-5, 1e-4} per size;
  - selected per arm and size on sel_panel2 (192 searched train-split theorems, 8 expansions, sample seed 51),
    summing over both seeds;
  - ties go to 1e-4. This is Phase I's rule with the grid shifted down for the larger models.

## Evaluation (as Phase I, with one change)

- **Search:** 710 dev, S3 k 8, **32 expansions**, sample seeds 11 and 12, harness v2, uncached decoder, 20 shards.
- **Change:** the clock is raised to 1,800 s for 10M and 42M (600 s at 5M), so it stays non-binding.
  - The clock-cut fraction is reported. The target is ≤ 5%.
  - Expansions are the matched budget.

## Endpoint and gate

- **Per size:** Δ = B-samp − A+x, paired by theorem and search seed, mean over training seeds, with the two-stage
  bootstrap (90%).
- **Also reported:** beyond-U (U = dev symbolic ∪ A0 proofs, as Phase I), solves per arm, and clock cuts.
- **G3 (plan):** at **42M**, Δ > 0 **and** the lower 90% bound > −2 → "scale-robust". Otherwise "not scale-robust".
- 10M is reported with the same statistics. There is no gate at 10M.
- **Trend:** Δ at 5M / 10M / 42M, descriptive.

**Pre-declared reading:**
- B-samp's positives were collected by the 5M D4 policy, so at larger sizes they are off-policy and may be easier
  than the model's own frontier.
- A shrinking Δ is therefore expected under the hypothesis "B-samp mostly teaches what the base already almost
  finds".

## Plan and cost

| stage | tickets | GPU-h (estimate) |
|---|---|---:|
| 42M bases, 2 seeds concurrent | b2p2-base42 | 4–8 |
| fine-tunes: 2 sizes × 2 arms × 2 lr × 2 seeds = 16 | b2p2-ft | about 2 |
| lr selection, 16 searches at 8 expansions on sel_panel2 | b2p2-sel | about 3 |
| evaluations: 2 sizes × 2 arms × 2 seeds × 2 sample seeds = 16 | b2p2-eval | about 4 (10M) + about 10 (42M; measured on the first ticket) |
| **total** | | **about 23–27**, hard stop 40 |

**Stop rules:**
- non-finite loss in a base → stop and report;
- if after the first 42M evaluation ticket the projected total exceeds 40, the 42M evaluations stop at seed 1 and
  the result is reported as incomplete (no G3 verdict).

**Script:** scripts/b2_phase2_chain.sh.

## Operational note 1 (2026-12-24 11:55, before any Phase II search outcome)

- **Change:** b2_finetune.py now runs models above 20M parameters in 4 contiguous chunks with activation
  recomputation.
- **Why:** 4 concurrent 42M fine-tunes at batch 64 would exceed the 46 GB card. The 10M fine-tunes already use
  about 43 GB together.
- **Recipe unchanged:** the loss is a mean of per-example terms, and per-example values do not depend on chunking
  (causal model, right padding).
  - CPU check on the D8-42M shape: loss identical; gradients within 3.6e-7 (largest gradient 0.98).
- 5M and 10M take the original code path unchanged.
- Fine-tune cost rises (recompute about 1.3×, and 42M is slower than estimated). The 40 GPU-h stop is unchanged.
