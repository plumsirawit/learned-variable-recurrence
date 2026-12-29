# Programme S stage 2: design addendum (frozen before calibration)

29 December 2026 · Science (swart). This fixes the concrete stage-2 design under prereg §3. The rules come from `H_comp_assessment.md` §4. It is written and committed before any stage-2 training run on the GPU; only CPU smoke runs (40 to 400 steps, 3,000-instance pools, 20 items) exist, and they were used only to check that the code runs and learns. Code: `scripts/ps2_env.py`, `ps2_models.py`, `ps2_train.py`, `ps2_tests.py`. Every result is labelled **synthetic**.

## 1. Environment

**Base system:** the v2-D2 braid rewriting environment (`lvr/bench_v2d2.py`), with all primitive moves checked by its `apply`.
- B+_5, generators 1–4.
- Word length n uniform in 10–14 for training and test alike, so test differs from training only in composition.
- Primitive action a = 2p + type: commutation at p, or the braid move at p..p+2.

**Procedure library: K = 6 named macros,** each a fixed sequence of primitives at offsets from an anchor. They were chosen by structure alone, before any training, from all sequences of 2–4 primitives without immediate repeats:
- geodesic (rewrite distance equals length) on ≥ 90% of applications;
- applicable on ≥ 20% of random length-12 words;
- covering lengths 2–4, with 3 of the 6 containing a braid move.

| macro | primitives (offset, type) |
|---|---|
| m0 | (0,c) (1,c) |
| m1 | (0,c) (1,c) (2,c) |
| m2 | (0,c) (1,b) |
| m3 | (0,b) (2,c) |
| m4 | (0,c) (3,c) (2,c) (1,c) |
| m5 | (0,b) (1,b) |

**Instance:**
- a random word u, then macros m_1..m_k, each applied at a uniformly random legal anchor; t is the result;
- the expanded primitive path must visit distinct words;
- mean expanded length on the final evaluation set: 2.5 (k = 1), 4.8 (seen pairs), 5.1 (unseen pairs), 7.4, 9.6, 12.0 and 14.3 (k = 3–6).

**Compositions:**
- Training uses k = 1 (all 6 macros) and 18 of the 36 ordered pairs (seed 20261229), each macro at least twice first and twice second.
- Evaluation categories:
  - k1 (seen);
  - k2seen (in distribution);
  - **k2unseen** (the 18 held-out pairs);
  - **k3–k6** (random macro sequences; all unseen, since training has k ≤ 2).

**Proof state and actions:**
- The state is the current word plus a goal stack whose bottom is t. A goal closes automatically when the current word equals it, as a Lean goal closes when proved.
- **PRIM a:** checked; an illegal move fails.
- **SUBGOAL w:** a stated intermediate word, pushed onto the stack. It is proved first, then the proof continues from it.
- Success means the stack empties within the budget of 2L + 2k + 4 model calls, where L is the reference expanded length. The budget is the same for every arm.
- Every success is a chain of checked primitive rewrites from u to t.
- Decisions are greedy.

## 2. Supervision (one decision = state, goal, type, target)

- **s0:** the flat expanded primitive path with goal t.
- **s1:** at each macro boundary (k − 1 of them), SUBGOAL(the boundary word), followed by that segment's primitives toward it.
- **s1sh:** as s1, but the k − 1 cuts are drawn uniformly without replacement from 1..L−1, so they are true intermediate words at random places. The number of stated words is the same and the structure is removed.

**Same data:** all three supervisions of a seed read the same 200,000-instance pool. The pool is half k = 1 (uniform macro) and half k = 2 (uniform training pair), with seeds 1, 2 and 3.

**Overlap:** evaluation (u, t) pairs that also occur in a training pool:
- seen categories: ≤ 5 of 500 (≤ 1%);
- unseen categories: 0.

**Deviation 1 (macro action type).** The prereg lists three action types: primitive, macro and stated subgoal. Stage 2 uses two, primitive and stated subgoal. The macros define the library and the composition structure, but there is no supertactic action. The reasons:
- A macro action used only under s1 would confound s1 against s1sh, because shuffled segments are not whole macros.
- It would also confound s1 against s0 through trace length.
- S2a and S2b concern stated subgoals.

The supertactic question belongs to stages 0 and 3.

## 3. Architectures (`stage2_tests.json`)

Common geometry: d 192, 6 heads, FFN 768. Bidirectional encoder over [CLS] cur goal with aligned RoPE, plus a segment embedding. Three heads: type, pointer (2 per position) and word (4 per position).

| arm | structure | params | train FLOPs (fwd + bwd, bs 256, n 12) |
|---|---|---:|---:|
| D8 | 8 untied blocks | 3,562,376 | 1.394e11 |
| D4 | 4 untied blocks | 1,782,920 | 0.697e11 |
| RLN | prelude 1 + 2 shared core blocks × T = 3 + coda 1, LN_c after each pass | 1,783,304 | 1.394e11 |
| E | RLN + W[t] = W₀ + U diag(g[t]) Vᵀ on all 8 core matrices, ρ = 8, g = MLP(LN(mean-pool H[t])) | 1,849,352 | 1.451e11 |

**Matching (torch FlopCounterMode):**
- FLOP ratios to D8: RLN 1.000, E 1.041.
- Parameter ratios to D4: RLN 1.0002, E 1.037.

All four are within 5%.

**E checks:**
- The last MLP layer is zero-initialised, so g ≡ 0 and E equals RLN exactly (max |Δ| = 0 at T = 1, 3 and 6).
- A nonzero g changes the output.
- The float64 gradcheck passes for the embedding, U and the hypernetwork output layer.

**Training (identical for every arm):**
- imitation over all three heads;
- AdamW at lr 1e-3, betas (0.9, 0.95), weight decay 0.01 on matrices, 100 warmup steps then constant;
- gradient clipping at 1.0, bf16 autocast;
- 4,000 steps at batch 256 decisions;
- n drawn uniformly per batch.

No per-arm lr search; the same setting is used throughout, and this is disclosed. RLN and E train and test at T = 3. A test-time T sweep (1, 2, 4, 6; k4 and k6, 200 items) is descriptive only.

## 4. Endpoint and decision rules

**Primary endpoint:** verified success on the unseen categories. It is the unweighted mean over k2unseen, k3, k4, k5 and k6, on the final evaluation set (seed 20261230, 500 items per category, identical for every run).

**Interaction (S2a, X = RLN; S2b, X = E):** I = (X×s1 − X×s0) − (D8×s1 − D8×s0), in points.
- D8 (FLOP-matched) is the primary D. D4 (parameter-matched) is reported as secondary.
- The interval is a 90% t-interval (df 2) over the 3 seed-paired interactions. Seed i shares the pool and initialisation seed across all arms.
- A two-stage bootstrap (seeds, then items) is reported descriptively.

**Verdicts:**
- **Not supported:** |I| ≤ 3 with the interval including 0, **or** X×s1 ≤ X×s1sh on the endpoint (seed mean).
- **Supported in scope:** I ≥ 5, the interval excludes 0, and the OLS slope of the seed-mean interaction over k = 2 (unseen pairs), 3, 4, 5 and 6 is positive.
- **Otherwise:** inconclusive.

**S2c (descriptive):** the share of episodes that use SUBGOAL and the mean number of subgoals, by arm and k.

## 5. Calibration (prereg stop) and order

**Calibration, one gpucoord ticket of ≤ 0.5 GPU-h:**
- D8×s0 seed 1 and E×s1 seed 1 at the full settings above.
- Evaluated on a separate calibration set (seed 20261231, 300 per category).
- The calibration set is never used for the verdict.

**Stop rule:** stop if no category k2unseen–k6 gives 20–80% verified success for D8×s0; report and propose to the director. E×s1 is there only to time the slowest arm and to check the subgoal path at scale. Its numbers are not read for any decision.

**If calibration passes:**
- 36 cells: 4 arms × 3 supervisions × 3 seeds, all trained fresh.
- Several processes share the GPU inside each ticket.
- The settings are not changed after calibration. The only exception is the stop rule.

## 6. Budget

- **GPU:** ≤ 6 GPU-h including calibration (prereg). The 36-cell projection comes from calibration timing and is recorded here before the main runs.
- **CPU (Programme S cap 175 core-h; 166.4 used before stage 2):**
  - stage-2 preparation so far: about 0.6 core-h for the macro scans, tests, CPU smokes and pools;
  - GPU jobs are systemd-accounted (`OMP_NUM_THREADS=1`, blocking CUDA sync);
  - if calibration projects stage 2 beyond the remaining CPU, Science asks the director before the main runs.

## 7. Calibration result (recorded 2026-12-29 12:54 CET, before any main run)

**Ticket:** `progS-s2-cal`, 0.049 GPU-h, rc 0 for both cells. CPU, systemd-accounted: D8×s0 102 s and E×s1 177 s, so about 0.08 core-h.

**Stop rule: not triggered.** D8×s0 seed 1 on the calibration set (300 per category):

| k1 | k2seen | k2unseen | k3 | k4 | k5 | k6 |
|---:|---:|---:|---:|---:|---:|---:|
| 100.0 | 99.3 | 94.3 | 80.7 | **61.0** | **50.7** | **41.0** |

k4, k5 and k6 lie in 20–80%, so the regime discriminates.

**E×s1 seed 1:** recorded for timing and as a mechanics check. As §5 specifies, it is not read for any decision.
- Success: k1 100, k2seen 63.0, k2unseen 21.0, k3 5.3, k4 2.0, k5 0.7, k6 0.3.
- SUBGOAL is used in 91–100% of episodes with k ≥ 2, so the subgoal path is live.
- The settings are unchanged.

**Timing:**
- Training: 91 s (D8) and 146 s (E) for 4,000 steps, with two processes sharing the GPU.
- Evaluation: 6 s and 25 s.
- Peak GPU memory: under 0.7 GB.

**Projection for the 36 main cells (4 processes in parallel):** about 0.5–1 GPU-h and about 1.5 CPU core-h.
- One gpucoord ticket, declared at 2 h.
- Stage-2 GPU total: ≤ 1.1 of 6.
- Programme S CPU after stage 2: about 168.7 of 175.
