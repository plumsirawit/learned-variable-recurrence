# v2-D2a per-seed results: P-L6 vs P-S14

**Extracted 21 Dec 2026 from the original run records. No retraining, no new inference, no regenerated problems.**

- **Script:** scripts/extract_d2a_per_seed.py.
- **Machine-readable values:** reports/v2D/d2a_per_seed.csv, one row per arm × seed × distance, with opt, solve and
  act in %.

## Setup (from reports/preregistration_v2D2.md, frozen 14 Dec 2026 16:27 CET)

**Task:** goal-conditioned equational rewriting in the positive braid monoid B⁺₄.
- Given words u and t with u = t, the model rewrites u into t, using far commutation and the braid relation.
- It makes one decision per step and must HALT exactly at t.
- Training: n ∈ U{8..12}, d ∈ U{0..6}.
- The cells below are **n = 12**, at distances d = 6–16 (d > 6 is beyond the training range).

**Metrics:**
- **opt** (optimal-proof rate): halts at t in exactly d steps.
- **solve** (ordinary solve rate): halts at t within 2d + 4 steps.

**Arms** (both use the policy head P: a pointer over (position, axiom) + HALT; the environment applies the action):

| | P-L6 | P-S14 |
|---|---|---|
| body | encoder + shared 2-block core × 6 + decoder (looped) | 14-block stack (no sharing) |
| parameters | **1,954,243** | **6,834,083** |
| block applications per decision | 14 | 14 (compute-matched) |
| training | 8,000 steps, bs 256, AdamW lr 1e-3 | same |
| train wall-clock s (s17 / s18 / s19) | 712 / 779 / 768 | 691 / 720 / 717 |

- Model width: d = 192, 6 heads, FFN 880, RoPE.
- Seeds 17, 18, 19 set the initialization and the training-data stream. The seed number pairs the arms only in that
  sense.

**Evaluation:**
- 500 test problems per (n, d) cell from `Random(TEST_SEED·1000 + 100n + d)`, with TEST_SEED = 20261216.
- The **same 500 problems** for every arm and seed.
- Each run evaluated them once, at the end of training.

## 1. Optimal-proof rate (opt, %), n = 12

| arm | seed | d6 | d8 | d10 | d12 | d16 |
|---|---|---|---|---|---|---|
| P-L6 | 17 | 100.0 | 98.6 | 94.2 | 88.2 | 68.4 |
| P-L6 | 18 | 100.0 | 99.2 | 93.4 | 90.0 | 65.4 |
| P-L6 | 19 | 100.0 | 99.6 | 94.6 | 89.4 | 67.8 |
| P-S14 | 17 | 100.0 | 99.0 | 95.0 | 91.6 | 68.2 |
| P-S14 | 18 | 99.8 | 99.4 | 94.4 | 88.6 | 59.8 |
| P-S14 | 19 | 100.0 | 98.8 | 93.8 | 89.6 | 66.2 |

## 2. Mean over d = 12 and d = 16, and paired differences (opt, %)

| seed | P-L6 | P-S14 | L6 − S14 |
|---|---|---|---|
| 17 | 78.3 | 79.9 | −1.6 |
| 18 | 77.7 | 74.2 | +3.5 |
| 19 | 78.6 | 77.9 | +0.7 |
| **mean** | **78.20** | **77.33** | **+0.87** |
| sample SD (n − 1) | 0.46 | 2.89 | 2.55 |

**Reading:** L6 is within noise of S14 at 0.29× the parameters, at equal block applications. The preregistered H6c
criterion was L6 ≥ S14 − 3 on this mean, and it passes.

S14 has the larger between-seed spread. Its seed 18 is the low outlier at d = 16 (59.8).

## 3. Ordinary solve rate (solve, %), n = 12 (separate metric)

| arm | seed | d6 | d8 | d10 | d12 | d16 | mean d12, d16 |
|---|---|---|---|---|---|---|---|
| P-L6 | 17 | 100.0 | 99.2 | 96.2 | 92.8 | 73.2 | 83.0 |
| P-L6 | 18 | 100.0 | 100.0 | 96.0 | 93.6 | 73.2 | 83.4 |
| P-L6 | 19 | 100.0 | 99.8 | 96.0 | 94.0 | 78.0 | 86.0 |
| P-S14 | 17 | 100.0 | 100.0 | 97.8 | 96.4 | 79.8 | 88.1 |
| P-S14 | 18 | 99.8 | 99.6 | 95.8 | 91.6 | 65.0 | 78.3 |
| P-S14 | 19 | 100.0 | 100.0 | 96.4 | 95.0 | 75.0 | 85.0 |

Solve, mean over d12 and d16:

| | P-L6 | P-S14 | L6 − S14 |
|---|---|---|---|
| per seed (s17, s18, s19) | 83.0, 83.4, 86.0 | 88.1, 78.3, 85.0 | −5.1, +5.1, +1.0 |
| mean | 84.13 | 83.80 | **+0.33** |
| sample SD | 1.63 | 5.01 | 5.13 |

## 4. Per-instance breakdown (both solved / L6 only / S14 only / neither)

**Unavailable.** The D2a runner (scripts/train_v2d2.py) recorded only aggregate rates per (n, d) cell:
- result.json `test`;
- log.jsonl;
- the .out logs.

The 14 Dec backup contains the same files and nothing more. No per-problem outcomes were saved.

Recovering the overlap would require re-running inference with the saved weights on the regenerated test
problems. The request excluded that, so it was not done.

## 5. Reproduction of the published aggregates (reports/v2D/results_d2a.md, commit ceda0ce)

Seed means recomputed from the per-seed values, against the published table (rounded to 0.1):

| arm | metric | d6 | d8 | d10 | d12 | d16 | published |
|---|---|---|---|---|---|---|---|
| P-L6 | opt | 100.00 | 99.13 | 94.07 | 89.20 | 67.20 | 100.0 / 99.1 / 94.1 / 89.2 / 67.2 ✓ |
| P-S14 | opt | 99.93 | 99.07 | 94.40 | 89.93 | 64.73 | 99.9 / 99.1 / 94.4 / 89.9 / 64.7 ✓ |
| P-L6 | solve | 100.00 | 99.67 | 96.07 | 93.47 | 74.80 | 100.0 / 99.7 / 96.1 / 93.5 / 74.8 ✓ |
| P-S14 | solve | 99.93 | 99.87 | 96.67 | 94.33 | 73.27 | 99.9 / 99.9 / 96.7 / 94.3 / 73.3 ✓ |

**Other checks:**
- The published per-cell [min–max] ranges also match. Example: P-S14 opt d16 [60–68], from 59.8 to 68.2.
- The published H6c inputs ("P: L6 78.2, S14 77.3") match the means in §2.
- **All values reproduce.**

## 6. Provenance

| file | sha256 |
|---|---|
| runs_v2d/d2a_P-L6_s17/result.json | cf9fdfeab30494f75bf07c7878392fa744cb66b0d183a4b558a3d3b386b1f44d |
| runs_v2d/d2a_P-L6_s18/result.json | d16453e24b6e9d04bc0210c420f87963a32f9446bfc59555a6391a4627d478f5 |
| runs_v2d/d2a_P-L6_s19/result.json | 1736891bd038691e174694ec4dada6daf1ac1e445ae4cf98e1527917177a4430 |
| runs_v2d/d2a_P-S14_s17/result.json | 022eb9cc72b3168c3e6201093f3abd7ce49966bf7410b9900ea60bf2559ea2ac |
| runs_v2d/d2a_P-S14_s18/result.json | e7a26663d462ba005e10831fd6cd2872feeb88d23eb8bbdc90c8ee2cf52c87fc |
| runs_v2d/d2a_P-S14_s19/result.json | 8e05994302d46d8fc0f8af5768d856672cdd676679a2d0be73cf616b06d2f0bd |

- **Files:** /tmp/lvr-spongn/runs_v2d/d2a_P-{L6,S14}_s{17,18,19}/result.json, written 14 Dec 2026 between 16:40 and
  17:22 CET.
- **Backup:** they are byte-identical to the copies in /tmp/lvr-spongn/backups/v2-20261214.tar.gz (sha256
  9f7124f8…ff69).
- **Code:** runner scripts/train_v2d2.py; analysis scripts/analyze_v2d2.py (commit cfdb4a8); results and conclusions
  in commit ceda0ce.
- **Grid:** configs/v2D/d2a.jsonl.
- **Disclosure:** these are D2a **test-split** numbers on a synthetic generator. The preregistration discloses that
  the test numbers were read as runs finished (cfdb4a8).
