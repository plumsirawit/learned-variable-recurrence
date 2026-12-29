# Programme S stage 1: AND/OR goal decomposition with lemma proposals (report)

29 December 2026 · Science (swart). This reports prereg §2 (`prereg.md`, frozen 2026-12-28 22:27 CET) under the stage-1 addendum (`stage1_addendum.md` §§1–11). Analysis script: `scripts/ps1_analyze.py`. Per-item records stay in `/tmp/lvr-spongn/programme_s/stage1/`.

## Verdict

**S1 is not supported.** Both preregistered "not supported" conditions hold:
- the 90% interval of AO − max(S3, Restarts) lies within ±1.5 points;
- AO's gain does not exceed AO-split's.

AO with lemma proposals is slightly *worse* than the current S3 search at a matched Lean-call budget.

## Primary endpoint

**Setup:**
- 710-theorem dev panel; L = 160 Lean calls per theorem.
- B-samp 5M checkpoints s1, s2, s3 × sample seeds 11, 12, so 4,260 searches per arm.
- Verified solves only, from the unchanged full-file verifier.

| arm | verified (of 4,260) | mean verified % | ck1 / ck2 / ck3 (of 1,420 each) |
|---|---:|---:|---|
| **S3** (current search) | 877 | **20.59** | 285 / 298 / 294 |
| Restarts (2 × 80 calls) | 865 | 20.31 | 280 / 298 / 287 |
| **AO** (AND/OR + lemma proposals) | 851 | **19.98** | 278 / 290 / 283 |
| AO-split (AND/OR, no lemma child) | 851 | 19.98 | 278 / 290 / 283 |

**Comparison with the comparator** (max(S3, Restarts) = S3):

| | value |
|---|---|
| **Δ = AO − S3** | **−0.61 points** |
| 90% CI (two-stage bootstrap: theorems, then checkpoints; 10,000 replicates; max re-taken in each replicate) | **[−1.17, −0.12]** |
| Pooled exact McNemar, AO vs S3, over (checkpoint, seed, theorem) | AO only 52, S3 only 78; p = 0.028 (two-sided) |
| AO-split − S3 | −0.61 points, 90% CI [−1.17, −0.12] |

**Verdict rules (fixed in the prereg):**
- Supported needs Δ ≥ +2 and the lower bound > 0. Neither holds.
- Not supported if the CI lies within ±1.5 points (it does), or if AO's gain ≤ AO-split's (it does).

**Direction:** AO is below S3 in every checkpoint, by 7, 8 and 11 solves. The decomposition costs about 0.6 points of the panel at this budget.

## Mechanism counts (AO arm, descriptive)

| measure | value |
|---|---:|
| AO verified proofs that use a proposed lemma | **0 of 851** |
| lemma proposals (`have h : T` stubs added to the candidates) | 5,976, i.e. 1.40 per search |
| lemma children proved true | **0** |
| proposed lemmas proved but unused | 0 |
| expansions whose candidates include a stated lemma | 5,415 of 98,214 (5.5%) |
| AND nodes | 35,991 (8.4 per search) |
| cache hits | 52,899 (12.4 per search) |
| non-local fallbacks | 21,574 |
| assembly failures | 0 |
| gained / displaced solves vs S3 | 52 / 78 |

**AO and AO-split agree solve-for-solve, with identical proofs.** On checkpoint 1, seed 11, all 710 theorems have the same verified flag and the same proof in both arms. Search trajectories differ in 134 of the 710, because the lemma stubs do run and spend Lean calls, but no lemma child was ever closed.

**Reading.**
- With these 5M models, the lemma mechanism never contributed: the models propose stated lemmas (5.5% of expansions) but never prove one at L = 160.
- The −0.6 points therefore comes from the AND/OR decomposition itself: separate goal searches, `pick_goal` calls and the split budget. It does not come from lemma proposal. Caching (12 hits per search) does not make up the overhead.
- Restarts are also slightly below S3 (−0.28 points), consistent with S3's single best-first search using the budget well at this size.

**Scope.** This is a negative result for *existing 5M models with no lemma-specific training* on this Lean dev panel at this budget. It does not show that lemma recursion cannot help a model trained to prove its own stated subgoals. That question is stage 2's synthetic test and would need stage 3's training. Recursive decomposition itself is prior art (prereg §0).

## Deviations and notes (disclosed)

1. **Execution environment, from checkpoint 2 on** (addendum §§9–10): `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 LVR_CUDA_BLOCKING=1`. Checkpoint 1 ran without it. An identity test on training-split theorems found 366/366 identical outputs.
2. **CPU cap raised twice**, on cost measurements only: from 130 to 155 core-h (director 970793d8), then to 175 core-h (7a1919e0). No outcome was read for either decision.
3. **Checkpoint-2 rc = 2** was a script artefact: the runner was edited while running. The data are complete and the summary ok (addendum §11).
4. **Mechanism-count labelling for `suffices`**, found after the outcomes were read. It affects only the descriptive count above.
   - In the Lean REPL, `have h : T` opens the goals [T, continuation], so its first AND child is correctly labelled the lemma.
   - `suffices h : T` opens [continuation, T], so the code labels its continuation as the lemma child.
   - This does not change any search, solve or verdict. The labels feed only the `lemma_true` and `lemma_used` counters.
   - Even with the mislabelled continuations included, `lemma_true` is 0, so the true count of proved `have`/`suffices` lemmas is also 0.

## Cost

| | used | cap |
|---|---:|---:|
| Programme S CPU, systemd-accounted (stage 0, calibration, mechanics, smoke, CPU-fix test, checkpoints 84.7 + 34.5 + 33.8) | **166.4 core-h** | 175 |
| Stage-1 GPU (gpucoord lock time, including calibration, mechanics, smoke and CPU-fix test) | **8.36 GPU-h** | 12 |

## Next (per prereg §§3–5)

- Stage-2 calibration (≤ 0.5 GPU-h), then stage 2 (≤ 6 GPU-h), the synthetic recurrence and hypernetwork mechanism test. It is unaffected by S1.
- **Stage 3** is proposed to Plum only if S2a or S2b is supported, since S1 is not.
- Item D, the teacher-scaffold pilot, runs now that stage 1 has released the GPU. It tests whether a stronger teacher can supply *provable* stated lemmas, which these 5M models could not.
