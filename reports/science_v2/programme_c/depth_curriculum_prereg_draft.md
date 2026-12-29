# 42M depth curriculum: "how far can r go?" (preregistration DRAFT)

**Status: DRAFT for Plum's review.** Requested by director note `1301c4b6`, prereg 2.
- **Nothing runs** until a director note approves it with costs.
- **Executor:** assumed to be Prover-Euler (Euler caps of 16 GPUs, 256 cores and 1,024 GB, per `0e984c7b`), after C1, and not competing with C2.
- **Open choices:** items marked **[fix at freeze]** are set from measured rates, never from outcomes.

## 1. Question

**Plum's question.** Keep the model at 42M and keep raising the recurrence depth r through continued supervised training, later with expert iteration and RLVR. Does solving keep improving as r grows, towards r ≈ 100?

**Operational question.** For R-LN-42M continued at training depth r̄ = 6 → 12 → 24 → 48 (→ 96), with a stabilizing change, do verified solves on miniF2F Valid rise with r̄? Two controls separate this from "more training" and from "more compute":
1. **continued training at r̄ = 3** for the same updates;
2. **a dense model** at matched training FLOPs, also compared at matched inference FLOPs.

## 2. Prior evidence (our own; this draft must not repeat a failed test)

**C0 gate (iii)** (`../c0_verdict.md`) and the depth diagnostics (`../r_depth_diagnostics.md`), for R trained at r ~ 1 + Poisson(2) capped at 6:
- dev NLL is minimised at r = 3, the training mode. It is +0.014 at r = 6 and +0.08 to +0.10 at r = 12.
- Greedy exact match is flat from r = 2 to 6 and declines beyond.
- Outputs change with depth: only 15% are identical to r = 3 at r = 12. "Extra iterations re-sample rather than refine": the iterates drift and are not contractive.
- Search at r = 6 is −18 solves at the full budget, and about −4 to −8 at matched expansions.
- **Conclusion carried forward:** untrained extrapolation fails. Any depth claim must be compute-matched by expansions or FLOPs, not by clock.

**The denoising pilot** (`../denoising_pilot_report.md`) was uninformative: a ceiling effect on a shortcut panel. It neither supports nor refutes refinement training.

**Literature** (each to be verified at freezing; none used as evidence here):
- input re-injection and progressive loss against "overthinking" (Bansal et al., 2022);
- recurrent-depth language models trained at mean r ≈ 32 with truncated backpropagation (Geiping et al., 2025);
- tiny recursive and hierarchical reasoning models with deep supervision (TRM; HRM).

**Implication.** The new ingredient has to be **training at depth** with a **stabilizer**, so that later iterations refine instead of drift. This draft tests exactly that. It does not re-test extrapolation from shallow training.

## 3. Model change (flagged; needs a parity test)

The frozen Programme C model code requires 1 ≤ r ≤ 6 (Prover-Euler check-in 9). The curriculum needs r up to 96. This draft therefore requires a **model-code change** with three parts.

**(a) Depth limit lifted.** The cap of 6 is removed.

**Parity test:**
- at every r ∈ {1, …, 6}, the changed code reproduces the frozen code's logits on fixed fixtures for both R-LN-42M checkpoints, bit-for-bit, or within bf16 tolerance where kernels differ (stated);
- the r = 48 forward equals 48 explicit applications of the core block.

**(b) Input re-injection, function-preserving at initialization.** Each core pass becomes:

s_{t+1} = core(LN(A · [s_t ; e]))

where e is the prelude output and A ∈ ℝ^{d × 2d} is initialized to [I, 0].

- **Parity test:** with A = [I, 0], outputs equal the unmodified model's at every r ≤ 6.
- **Parameters added:** 2d² = 1.6M (+3.8%), reported. The dense control gets no compensating parameters; the +3.8% is stated as a confound bound.

**(c) Truncated backpropagation.**
- **Forward:** r iterations run, with gradients only through the last K = 8 (Geiping-style). The earlier iterations run without gradients.
- **At r ≤ 8:** full backpropagation, identical to the frozen step code.
- **Parity test:** at r ≤ 8, one step equals `fit.py`'s step within bf16 tolerance, by the C1 parity procedure.

**Training depth per stage.** r ~ 1 + Poisson(r̄ − 1), capped at 2r̄. The mean is ≈ r̄, which generalizes the frozen sampler (r̄ = 3 is Poisson(2) + 1).

## 4. Arms

**Base checkpoint:** the R-LN-42M pass-4 checkpoints, training seeds 1 and 2. R-LN-21M is optional, only if the budget remains at the end.

**Data:** the unchanged Programme C training view (v0.3.2 pairs; the same encoder, filters, 192-character cap and 1,200-character goal window), continued with fresh seeded orders.
- **Stated caveat:** this is pass 5 onwards over in-sample data.

**Optimizer:**
- AdamW resumed from the pass-4 state;
- **lr 1e-4** constant after a 500-step warmup at the start of each stage;
- clip 1.0, batch 64, bf16;
- **U = 18,126 updates per stage**, i.e. one pass.

| arm | description | seeds |
| --- | --- | --- |
| **DC-inj** (primary) | stages r̄ = 6, 12, 24, 48, with input re-injection (§3b) and truncated BPTT (K = 8); r̄ = 96 only if the budget allows (§8) | 1, 2 |
| **DC-prog** (secondary) | the same stages and truncation, without re-injection. It adds the progressive loss (Bansal et al.): per step, run n ~ U{0, …, r − K} iterations without gradients, then K with gradients from the detached state, and mix α = 0.5 of this loss with the standard last-iteration loss | 1 |
| **C3** (training-more control) | continued at r̄ = 3 (the frozen sampler, no re-injection) for the same updates (4 × 18,126), with checkpoints at each stage boundary | 1, 2 |
| **C3-inj** (stabilizer control) | as C3, with re-injection added | 1 |
| **Dense-F** (FLOP control) | D8-42M continued from its pass-4 checkpoint until its cumulative training FLOPs equal DC-inj's at each stage boundary (profiler-measured), with checkpoints at those boundaries | 1, 2 |

C3-inj separates the stabilizer from depth.

## 5. Evaluation

**Protocol.** Each checkpoint is scored on miniF2F **Valid**, search seed 41, with the frozen S3 protocol (8 expansions, k = 8, 192 cap, 10 s / 1,800 s) and the test-time r stated per cell.
- **Expansion budget is primary;** the clock is non-binding by design.
- **Clock-cut fraction:** reported per cell. A cell where it exceeds 10% is flagged.

**Test-time r sweep, per DC stage:** r ∈ {3, r̄, 2r̄}, with 2r̄ ≤ 96.
- **Seed 1** gets the full sweep.
- **Seed 2** is scored at r = r̄ only.

**Controls:**
- C3 at r = 3 at each boundary;
- C3-inj at r ∈ {3, 12} at the r̄ = 12 and r̄ = 48 boundaries;
- Dense-F at each boundary.

**Matched inference FLOPs.** The Dense-F seed-1 checkpoints at the r̄ = 12 and r̄ = 48 boundaries are each run once at **128 expansions**. Their verified-by-expansion curves then give dense solves at 8, 16, 32, 64 and 128 expansions by the exact prefix property (`evaluation.md` §2).

128 expansions is 16× the search FLOPs of an 8-expansion dense search. That matches DC up to about r = 32: R-LN-42M at r = 32 costs ≈ 66/8 × 1.96 ≈ 16× D8-42M per token. **Beyond that, the dense curve is not measured and is not extrapolated.**

DC cells are placed on a solves-against-inference-FLOPs plot using profiler-measured FLOPs per search. The comparison is DC at r against Dense-F at the expansion count with equal search FLOPs.

**Mechanism diagnostics** (no search; 2,000 fixed dev pairs from the Programme C dev view, never miniF2F):
- teacher-forced NLL against r;
- the fixed-point residual ‖s_{t+1} − s_t‖ / ‖s_t‖ over iterations;
- the share of greedy outputs identical between r and r + 1.

**Test at the end only.** The single best (arm, stage, r) by Valid, plus C3 and Dense-F at their matching points, is scored once on miniF2F Test at seed 41. Valid and Test are never pooled.

## 6. Hypotheses and decision rules

**H-D1 (depth helps after training at depth; primary).**
- **Comparison:** DC-inj at r = r̄ against C3 at r = 3 at the same boundary, on Valid.
- **Test:** exact one-sided McNemar pooled over the 2 seeds (2 × 244 paired items) at the **last completed stage**.
- **Supported** iff pooled Δ ≥ +4 points, p < 0.05, and Δ > 0 in both seeds.

**H-D2 (keeps improving; descriptive with a rule).**
- **Measure:** the seed-mean solves at r = r̄ across stages.
- **"Keeps improving"** iff every stage is ≥ the previous one − 2 points and the last stage is ≥ the first + 4 points.
- **Also reported:** the slope against log₂ r̄ with a bootstrap CI over items.

**H-D3 (refinement, not drift).**
- **Measure:** within a stage, solves at r = 2r̄ against r = r̄ (seed 1), plus the fixed-point residual.
- **"Refines"** iff solves at 2r̄ are within −2 points of r̄ and the residual falls over iterations. This is the failure mode C0 found, now tested on depth-trained models.

**H-D4 (against dense at matched compute).** DC-inj's best cell against Dense-F:
- at matched training FLOPs (same boundary, 8 expansions);
- at matched inference FLOPs (Dense-F at FLOP-equal expansions).

It is reported with a pooled McNemar test where paired, and is descriptive otherwise.

**Interpretation.** Depth beats "more training" only if H-D1 holds against C3 *and* the gain exceeds C3-inj's gain over C3. Otherwise the stabilizer, not depth, explains it.

**Futility stop.** If two consecutive stages both show DC-inj at r = r̄ at least 5 points **below** C3 at the same boundary (seed mean), stop the curriculum and report.

**Divergence stop.** Stop that arm if any of these happens:
- non-finite loss;
- training loss > 2× its pass-4 value over 500 updates;
- the fixed-point residual grows across iterations at the stage's r̄ on the diagnostic pairs.

**Next step (not in this preregistration).** Expert iteration and then RLVR at the best stage, reusing the C1 and C2 designs. They need their own amendment.

## 7. Cost per search as r grows (to report)

**Block applications per token:** 2 + 2r for R-LN-42M (d = 896), against 8 for D8-42M (d = 640) and 4 for D4-42M (d = 896).

| comparison | ratio at r = 100 | note |
| --- | ---: | --- |
| R-LN-42M at r = 3 | **≈ 25×** | the director note's figure; true against its own r = 3 cost |
| D8-42M | **≈ 49×** | about (896/640)² ≈ 1.96 more per block |
| D4-42M | ≈ 50× | |

The draft reports profiler-measured FLOPs and searches per GPU-hour per (arm, r).

## 8. Compute (draft estimates; [fix at freeze] from measured Euler rates)

**Training.** One R-LN-42M pass at r̄ = 3 is the unit, ≈ 0.4–1.0 GPU-h on a 4090. This is inferred from the v0.3.2 fit's 14,834 s for 4 passes under 3-way L40S concurrency.

Costs per stage, relative to that unit, with truncated BPTT:

| r̄ | 6 | 12 | 24 | 48 | 96 |
| --- | ---: | ---: | ---: | ---: | ---: |
| relative cost | 1.75 | 2.6 | 3.6 | 5.6 | 9.6 |

| item | units | GPU-h |
| --- | ---: | ---: |
| DC-inj to r̄ = 48, per seed | 13.6 | 5–14 |
| DC-inj, the r̄ = 96 stage, per seed | +9.6 | +4–10 |
| DC-prog, 1 seed | | ≈ 5–14 |
| C3 and C3-inj | 4 each | 1.6–4 each |
| Dense-F, matched, per seed | | 5–14 |
| **Total training (to 48)** | | **≈ 30–75** |

**Evaluation.** A miniF2F Valid cell at r = 3 is ≈ 0.6 GPU-h at Zahedi's measured 0.107 searches/s per card. A cell at r costs ≈ (2 + 2r)/8 of that:
- r = 12: ≈ 2 GPU-h;
- r = 48: ≈ 7.8 GPU-h;
- r = 96: ≈ 15 GPU-h.

The seed-1 sweeps to r̄ = 48 sum to ≈ 46 GPU-h. Seed-2 cells at r = r̄ add ≈ 14 GPU-h. Controls add ≈ 12 GPU-h (C3 at 8 cells, C3-inj at 4, Dense-F at 8), and the two 128-expansion dense runs add ≈ 10 GPU-h. **Total ≈ 85 GPU-h.**

**CPU:** Lean work is depth-independent at a fixed expansion budget.
- 36 standard cells × 244 ≈ 8,800 searches × ≈ 64 CPU-s ≈ 160 CPU core-h;
- the two 128-expansion runs are ≈ 16× Lean calls each, ≈ 140 CPU core-h;
- **total ≈ 300 CPU core-h.**

**Draft caps:**
- **≤ 160 GPU-h and ≤ 400 CPU core-h** to r̄ = 48;
- r̄ = 96 only if its projected training and its r = 96 cells fit the remainder, else it is reported as not run.

**Wall time:** with ≤ 16 GPUs and arms in parallel, ≈ 1–2 days, dominated by sequential stages within an arm.

## 9. Order and gates

1. Approval of this draft, with costs.
2. Model-code change and parity tests (§3).
3. C3, C3-inj, Dense-F and DC-inj stage 6 in parallel.
4. Stages in sequence, with each stage's scoring before the next stage's futility check.
5. Analysis.
6. Test at the end.

Nothing touches C1 or C2 GPUs (C2 has priority).

**Limits:** miniF2F, PutnamBench and the dev panel are never training data. Public git holds aggregates only. No release.
