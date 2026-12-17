# Q1 protocol: is the GR-5M scaling failure optimisation or architecture? (wave 1)

Frozen 16 Dec 06:03 CET, before any Q1 run. Plan: `plan_review3.md`. Runner: `scripts/train_prover_ac2.py`
(stage-1 supervised, AC domain), identical data, evaluation and Lean checks to stage 1c.

## Background

Stage 1b/1c: at lr 3e-4, GR-5M (d320, 4.94M) had 1/3 plateau seeds, and its good seeds (n7 d4: 56–59) were below
GR-2M (mean 64, 0/3 plateaus).

## Wave 1: no code changes (`configs/prover_q1a.jsonl`, 21 runs, seeds 17/18/19, warmup 1000)

| arm | params | lr | steps | question |
|---|---|---|---|---|
| GR-5M | 4.94M | 5e-5, 1e-4, 2e-4, 5e-4 (3e-4 from stage 1c) | 30k | lr sensitivity, plateau rate per lr |
| GR-5M long | 4.94M | 3e-4 | 60k | insufficient training? |
| GR-2M long (control) | 1.95M | 3e-4 | 60k | matched-steps control |
| GR-deep (10 blocks at d192) | 4.88M | 3e-4 | 30k | depth vs width at ~5M |

## Wave 2 (needs code; frozen separately before running)

- Width-aware μP-style parametrisation, with lr tuned at 2M and transferred.
- Function-preserving expansion: a trained GR-2M grown to 5M width.

## Reported

- Per run: dev and test greedy solve per cell; plateau = dev n6 d4 solve < 50% at the end.
- Per arm: mean and per-seed values; plateau count.
- Early-training diagnostics from the logs.

## Verdict criterion (fixed in plan_review3.md)

"Optimisation, not architecture" if some recipe gives a ~5M GR ≥ GR-2M (stage 1c, lr 3e-4) on dev at n ≥ 7
in ≥ 2/3 seeds with 0/3 plateaus. The ~5M recipes are GR-5M at some lr, GR-5M long, GR-deep, or a wave-2 arm.
GR-5M long is additionally compared with GR-2M long.

## Scheduling

Q1 has the lowest priority (Q3 → Q2 → Q1). It starts after the v1 k = 32 searches finish, with at most 4
concurrent jobs, sharing the GPU with Q3 training.

# Wave 2 (frozen 16 Dec 12:47 CET, before any wave-2 run): parametrisation and function-preserving growth

Code: `train_prover_ac2.py` options `mup_base` and `grow_from`/`grow_pattern`. Queue: `configs/prover_q1b.jsonl`,
12 runs, seeds 17/18/19, lr 3e-4 (the stage-1c GR-2M lr), warmup 1000, cosine to 0.1×. Same data, evaluation and
Lean checks as wave 1.

| arm | params | recipe | question |
|---|---|---|---|
| μP-GR5M | 4.94M | d320. Adam μP-style: hidden (block) matrices get lr × 192/320; zero-init readout; logits × 192/320. Embeddings, biases, LN at base lr. Base lr transferred from 2M. | Does width-aware parametrisation remove the 5M failure? |
| μP-GR2M | 1.95M | the same parametrisation at base width (equals SP except for the zero readout and logit multiplier, both identity-scale at d192) | Base check: μP at 2M must match stage-1c GR-2M. |
| grow-GRdeep | 4.88M | stage-1c GR-2M (30k steps) grown to 10 blocks: pattern O N O N N O N O N N; new blocks zero output projections. **Verified exactly function-preserving (max |Δlogit| = 0.0).** 15k more steps. | Does a function-preserving start avoid the 5M optimisation failure? |
| cont-GR2M (control) | 1.95M | the same stage-1c GR-2M, 15k more steps at 2M | Separates "more steps" from "more capacity" for grow-GRdeep. |

**Function-preserving width expansion (Net2WiderNet)** is exact only for integer width multiples, where
LayerNorm statistics are preserved by duplicating coordinates. d192 → d384 gives about 7.7M parameters, not 5M.
It is deferred, and this is disclosed.

**Verdict:** the wave-1 criterion applies. μP-GR5M or grow-GRdeep ≥ GR-2M at n ≥ 7 in ≥ 2/3 seeds with 0/3
plateaus ⇒ "optimisation, not architecture". grow-GRdeep is also compared with cont-GR2M at matched extra steps.

**Scheduling:** starts when the Q3 searches finish (lowest priority), maxj 2, alongside wave 1.

## Interim result, 17 Dec 01:00 (seeds 17 and 18; seed 19 pending)

Dev greedy solve (%), cells n6d4 / n7d4 / n8d4 / n10d4.

| run | seed 17 | seed 18 |
|---|---|---|
| GR2M, stage 1c (lr 3e-4) | 98 / 65 / 42 / 24 | 98 / 66 / 39 / 22 |
| GR5M, stage 1c (lr 3e-4) | 99 / 66 / 32 / 18 | **13 / 4 / 6 / 4 (plateau)** |
| GR5M lr 5e-4 | 95 / 52 / 31 / 20 | **4 / 2 / 1 / 0 (plateau)** |
| GR5M lr 2e-4 | **100 / 74 / 53 / 35** | **100 / 77 / 52 / 35** |
| GR5M lr 1e-4 | 100 / 68 / 41 / 20 | 100 / 77 / 54 / 30 |
| GR5M lr 5e-5 | 100 / 68 / 47 / 27 | 100 / 67 / 42 / 30 |
| GR5M, 60k steps at 3e-4 | 100 / 75 / 38 / 27 | **100 / 77 / 49 / 34** (escaped plateau by 10k) |
| GR2M, 60k steps at 3e-4 | 100 / 77 / 47 / 28 | 100 / 72 / 45 / 34 (55k) |
| GR 10 blocks (d192), lr 3e-4 | 100 / 77 / 47 / 29 | running |
| wave 2: μP GR5M (base 192, lr 3e-4) | 99 / 60 / 32 / 23 | **98 / 52 / 44 / 21** (no plateau) |
| wave 2: μP GR2M (base check) | 96 / 56 / 34 / 19 | running |
| wave 2: depth growth GR2M → 10 blocks, +15k | 100 / 70 / 46 / 24 | queued |
| wave 2: GR2M continuation control, +15k | 100 / 65 / 44 / 23 | queued |

**Reading (two seeds):**
- The GR-5M "scaling failure" is an optimisation failure caused by the learning rate.
- At lr ≥ 3e-4, GR5M can fall into a plateau: seed 18 failed at both 3e-4 and 5e-4.
- At lr 1e-4 to 2e-4, both seeds train normally, and GR5M beats GR2M at the larger sizes: n10d4 35 vs 22–24 at lr 2e-4.
- Our μP-style variant (hidden lr × 192/d, zero readout, logit multiplier), run at the base lr 3e-4, does not reproduce this gain; it is worse than plain GR5M at a lower lr. The width-scaled learning rate alone (lr 2e-4 ≈ 3e-4 × 192/320 = 1.8e-4) is what matters here.
- Update 02:00: on seed 18, μP GR5M at lr 3e-4 does not plateau (98 / 52 / 44 / 21), whereas plain GR5M at the same lr does (13 / 4 / 6 / 4). The parametrisation removes the instability but does not reach the tuned-lr result (77 / 52 / 35).
- Depth growth vs continuation (seed 17): 70 / 46 / 24 vs 65 / 44 / 23, a small edge that needs seeds 18 and 19.
- The verdict waits for seed 19, per the protocol.

### Plateau dynamics on seed 18 (update 17 Dec 03:00)

Step at which n6d4 dev solve first exceeds 50%; every run starts on the same plateau (~5% at 5k steps):

| run (seed 18) | escape step |
|---|---|
| GR5M lr 5e-5 | ≤ 5k (60% at 5k) |
| GR5M lr 1e-4 | ≤ 10k |
| GR5M lr 2e-4 | ≤ 10k |
| GR5M lr 3e-4, 60k cosine | ≤ 10k |
| μP GR5M lr 3e-4 | ≤ 15k |
| GR5M lr 3e-4, 30k cosine (stage 1c) | never (13% at 30k) |
| GR5M lr 5e-4 | never (4% at 30k) |

- The plateau is an early saddle that every run visits. What differs is whether, and when, a run escapes it.
- At lr ≤ 2e-4, escape is fast and reliable.
- At lr 3e-4, it depends on run details: the 60k-schedule run escaped and the 30k-schedule run did not.
  - Same seed and data order; the 60k schedule even keeps lr *higher* early on. GPU nondeterminism is a plausible reason.
- At 5e-4 the run stays stuck.
- **Updated reading:** the GR-5M failure is an optimisation phenomenon, plateau escape that is sensitive to lr, not an architectural limit. Once escaped, GR5M matches or beats GR2M: 60k at 3e-4 gives n10d4 34; lr 2e-4 gives 35.
- "Insufficient training" alone is not the cause: the stage-1c run at 3e-4 was still stuck at 30k, and the 5e-4 run never escaped. The robust fix is the lower, width-scaled lr. μP-style parametrisation also escapes, but more slowly and to a lower final value.

**Note (17 Dec 04:30, owner review):** the interim readings above that say "GR5M beats GR2M" compare a tuned GR-5M against GR-2M fixed at lr 3e-4. They bear on hypothesis A (the failure is optimisation instability) only. Whether an independently tuned GR-5M beats an independently tuned GR-2M (hypothesis B) is tested separately in q1c_protocol.md, with a symmetric lr sweep, dev selection, locked test, and matched-steps and matched-FLOPs comparisons. No claim about B is made from Q1.

### Interim update 17 Dec 04:15 (dev n6d4/n7d4/n8d4/n10d4, %; appended, design unchanged)

| run | s18 | s19 |
|---|---|---|
| deep GR10b (lr 3e-4, 30k) | 100/59/38/17 | queued |
| long GR2M 60k | 100/78/51/37 | — |
| μP GR2M | 98/50/34/12 | running |
| cont GR2M (+15k) | 98/75/46/24 | queued |
| grow GRdeep (+15k) | 100/71/46/23 | queued |
| GR5M lr 5e-5 | (see above) | 100/74/51/15 |

Deep-narrow GR10b at lr 3e-4 did not plateau on s18 but is the weakest non-plateau 5M-class run so far. Seed-19 runs continue; verdict waits for all three seeds.

### Interim update 17 Dec 06:15 (seed 19, dev n6d4/n7d4/n8d4/n10d4 %)

| run | s19 |
|---|---|
| GR5M lr 1e-4 | 100/75/46/16 |
| GR5M lr 2e-4 | 98/65/44/19 |
| GR5M lr 5e-4 | 98/64/45/22 (no plateau on s19) |
| μP GR5M | 98/59/28/12 |
| μP GR2M | 98/40/23/11 |
| cont GR2M (+15k) | 100/77/53/30 |
| grow GRdeep | 100/82/52/27 (at 10k, running) |
| long GR5M 60k | 98/70/48/27 (at 25k, running) |
| long GR2M 60k | 98/73/52/27 (at 20k, running) |
| deep GR10b | 97/82/59/37 (at 5k, running) |

The lr-5e-4 plateau is seed-dependent: s18 stuck (4/2/1/0), s17 and s19 trained.

## Final Q1 verdict, 17 Dec 08:00 (all 3 seeds; `scripts/q1_verdict.py`, dev only)

n≥7 = mean final dev greedy solve (%) over n7d4, n7d6, n8d4, n8d6, n10d4; in brackets dev n6d4; * = plateau.

| run | s17 n≥7 (n6d4) | s18 n≥7 (n6d4) | s19 n≥7 (n6d4) | mean n≥7 | plateaus | ≥ GR2M seeds | passes |
|---|---|---|---|---|---|---|---|
| s1c_GR2M | 41.9 (98) | 38.0 (98) | 47.3 (100) | 42.4 | 0/3 | -/3 | - |
| s1c_GR5M | 36.4 (99) | 3.1 (13)* | 36.4 (99) | 25.3 | 1/3 | 0/3 | no |
| q1_lr_GR5M_5e-05 | 46.4 (100) | 46.1 (100) | 47.8 (100) | 46.8 | 0/3 | 3/3 | yes |
| q1_lr_GR5M_0.0001 | 42.5 (100) | 53.3 (100) | 46.9 (100) | 47.6 | 0/3 | 2/3 | yes |
| q1_lr_GR5M_0.0002 | 52.5 (100) | 55.5 (100) | 41.7 (98) | 49.9 | 0/3 | 2/3 | yes |
| q1_lr_GR5M_0.0005 | 32.2 (95) | 0.6 (4)* | 41.7 (98) | 24.8 | 1/3 | 0/3 | no |
| q1_long_GR5M | 48.4 (100) | 54.4 (100) | 53.9 (100) | 52.2 | 0/3 | 3/3 | yes |
| q1_deep_GR10b | 53.4 (100) | 40.6 (100) | 62.7 (100) | 52.2 | 0/3 | 3/3 | yes |
| q1b_mup_GR5M | 35.9 (99) | 37.8 (98) | 32.7 (98) | 35.5 | 0/3 | 0/3 | no |
| q1b_grow_GRdeep | 48.1 (100) | 47.0 (100) | 55.0 (100) | 50.0 | 0/3 | 3/3 | yes |
| q1_long_GR2M | 53.9 (100) | 54.5 (100) | 47.8 (100) | 52.1 | 0/3 | 3/3 | - |
| q1b_mup_GR2M | 33.4 (96) | 28.7 (98) | 21.9 (98) | 28.0 | 0/3 | 0/3 | - |
| q1b_cont_GR2M | 44.5 (100) | 47.3 (98) | 54.7 (100) | 48.8 | 0/3 | 3/3 | - |

Paired comparisons (n≥7 dev, per seed):
- q1_long_GR5M − q1_long_GR2M: s17 -5.5, s18 -0.1, s19 +6.1; mean +0.2
- q1b_grow_GRdeep − q1b_cont_GR2M: s17 +3.6, s18 -0.3, s19 +0.3; mean +1.2

**Verdict (A):** optimisation, not architecture — passing recipes: q1_lr_GR5M_5e-05, q1_lr_GR5M_0.0001, q1_lr_GR5M_0.0002, q1_long_GR5M, q1_deep_GR10b, q1b_grow_GRdeep

**Reading.**
- Hypothesis A holds: the stage-1c GR-5M failure was an optimisation problem. At lr ≤ 2e-4, with a longer
  schedule, in a deep-narrow shape, or grown from a trained GR-2M, a ~5M GR is at least as good as GR-2M
  (stage 1c) on ≥ 2/3 seeds with no plateau. The plateau appears only at lr ≥ 3e-4, and only on some seeds.
- μP did not help: it removed the plateau but trained worse at both widths. Its 2M→5M transfer is not a fix.
- Depth vs width at ~5M: deep GR10b (52.2) ≈ wide GR5M-long (52.2); per-seed variance is larger than the gap.
- **This does not show that 5M beats 2M** (hypothesis B). With matched schedules the gap vanishes:
  long GR5M − long GR2M = +0.2 points (−5.5/−0.1/+6.1), and grow − cont = +1.2. B is tested in Q1c.
- Test numbers are reported after Q1c's dev-only selection has run, so that the locked test stays untouched
  until then.

**Pointer (17 Dec 14:50):** hypothesis B was tested in Q1c (`q1c_results.md`) and was not supported. On the
locked test, the tuned GR-2M is at least as good as the tuned GR-5M. This is a negative scaling result.

## Q1 test results (released 17 Dec 15:00, after the Q1c dev-only selection; `q1_verdict.py --test`)

Test greedy solve, n≥7 mean (%):

| run | s17 | s18 | s19 | mean |
|---|---|---|---|---|
| s1c_GR2M | 40.6 | 35.4 | 47.6 | 41.2 |
| s1c_GR5M | 35.5 | 1.8 | 34.8 | 24.0 |
| q1_lr_GR5M_5e-05 | 46.5 | 41.9 | 46.5 | 45.0 |
| q1_lr_GR5M_0.0001 | 44.4 | 53.9 | 45.4 | 47.9 |
| q1_lr_GR5M_0.0002 | 51.4 | 55.2 | 41.1 | 49.2 |
| q1_lr_GR5M_0.0005 | 30.9 | 0.8 | 39.1 | 23.6 |
| q1_long_GR5M | 49.0 | 54.2 | 51.2 | 51.5 |
| q1_deep_GR10b | 52.1 | 41.2 | 63.2 | 52.2 |
| q1b_mup_GR5M | 34.6 | 38.2 | 32.9 | 35.2 |
| q1b_grow_GRdeep | 46.8 | 46.3 | 55.2 | 49.4 |
| q1_long_GR2M | 51.3 | 51.7 | 48.9 | 50.6 |
| q1b_mup_GR2M | 30.3 | 30.3 | 23.0 | 27.9 |
| q1b_cont_GR2M | 42.6 | 46.0 | 52.1 | 46.9 |

The test results agree with dev. Every recipe that passes on dev is above stage-1c GR2M (41.2) on test. long GR5M (51.5) ≈ long GR2M (50.6).
