# Six architectures on miniF2F: the pretrained comparison

**Programme C · experiment report · 29 December 2026.** Written by the director from Science's reconciled record, [v032_pretrained_evaluation.md](v032_pretrained_evaluation.md) and [its CSV](v032_pretrained_evaluation.csv). The intervals in §5.3 are the director's own computation from the public aggregates. Science can check them.

**Status.** This report freezes the budget-8 pretrained comparison as it stood when the last cell finished, at 07:59 on 29 December (Zahedi check-in 701). Later work does not change it:
- follow-up A, which extends the same searches to 32 expansions;
- the paired McNemar tests;
- expert iteration (C1).

Each of these is reported separately.

## 1. Summary

We pretrained six policy architectures, two training seeds each, on the same Mathlib proofs. Each of the 12 models searched every miniF2F Valid and Test problem with two search seeds. In total there were 48 cells of 244 searches, or 11,712 searches. A proof counted only if Lean accepted the whole file on a fresh check.

- **Overall:** the models verified 16.9–17.4% of Valid searches and 15.9–16.4% of Test searches, per search seed.
- **The smallest model, R-LN-21M, has the highest rate on both panels:** 18.4% of Valid and 18.8% of Test. It is a recurrent model that applies two shared blocks three times.
- **D8-84M, the largest dense model, has the lowest rate on both panels:** 16.2% of Valid and 13.5% of Test. It also had the lowest training loss.
- **On Test, the recurrent arms led the dense arms they were matched with.** Each pair has equal executed depth and training compute. R-LN-21M led D8-42M by 2.7 points (H1), and R-LN-42M led D8-84M by 3.9 points (H2). Both differences kept their sign and size under each search seed.
- **On Valid, all five preregistered contrasts lie within ±0.7 points.**

**The comparison is not conclusive.** Valid and Test are two samples of one distribution, yet they disagree. The intervals in §5.3 condition on the 244 problems of each panel. Every Valid interval includes zero; on Test, only the H2 interval clearly excludes zero, and H1's touches it. The preregistered paired tests are still pending (§7). All scores are labelled potentially exposed (§6.1).

**What the result does support:**
- On this data and at this search budget, sharing layers across depth did not cost verified proofs, as far as these panels can resolve.
- More parameters or lower training loss did not buy more proofs.

## 2. Question and design

**Question.** At matched executed depth and training compute, does a policy that reuses its layers prove as many theorems as a dense policy with twice the unique parameters? The recurrent arms use R-LN: shared blocks, a carried LayerNorm and stochastic depth in training.

**Arms.** Every arm uses the same shared settings ([arms.json](arms.json)):
- a character-level vocabulary of 435 rows;
- pre-LN blocks with RoPE attention and head dimension 64;
- tied embeddings;
- a loss on tactic characters only.

| arm | structure | width d | block applications per token | parameters | mean pass-4 training loss |
|---|---|---:|---:|---:|---:|
| D8-42M | dense, 8 blocks | 640 | 8 | 42,291,328 | 0.125 |
| R-LN-21M | 1 prelude + 2 shared core blocks × 3 + 1 coda | 640 | 8 | 21,286,784 | 0.293 |
| R-LN-42M | as R-LN-21M | 896 | 8 | 42,188,160 | 0.222 |
| D4-42M | dense, 4 blocks | 896 | 4 | 42,186,368 | 0.150 |
| G4-42M | D4-42M with a band-16 structure mask on goal positions | 896 | 4 | 42,186,368 | 0.150 |
| D8-84M | dense, 8 blocks | 896 | 8 | 83,981,184 | 0.091 |

- **Recurrence count:** the R-LN arms trained with r drawn as 1 + Poisson(2), capped at 6. They were evaluated at r = 3.
- **Training losses** are in-sample means over the fourth pass ([v032_training_table.md](v032_training_table.md)). They measure fitting, not proving.

**Preregistered contrasts** ([protocol_prereg_draft.md](protocol_prereg_draft.md) §3), each left minus right:

| | contrast | held equal | differs | role in the protocol |
|---|---|---|---|---|
| H1 | R-LN-21M − D8-42M | width, executed depth, training FLOPs (within 0.03%) | half the unique parameters; carried LN; stochastic depth | primary, non-inferiority |
| H2 | R-LN-42M − D8-84M | the same, at width 896 | the same | secondary, non-inferiority |
| H3 | R-LN-42M − D4-42M | parameters | executed depth 8 against 4 | secondary, superiority |
| H4 | G4-42M − D4-42M | everything except the attention mask | the mask | secondary, superiority |
| H5 | D8-42M − D4-42M | parameters | depth against width | secondary, two-sided |
| H6 | H2 − H1 | | width and scale | exploratory |

## 3. Training

- **Data:** the published LVR-FormalMath v0.3.2 Mathlib revision. Training used all 1,160,027 published pair occurrences, as the owner's direct-pretraining order required (director `f907426`). There was no filter, holdout or benchmark screen.
- **Recipe:**
  - 4 passes of 72,502 updates;
  - batch 64;
  - peak learning rate 3e-4;
  - one shared encoder;
  - goals joined with a newline, keeping the last 1,200 characters;
  - tactics up to 192 characters.
- **Checkpoints:** all 12 pass-4 finals were reloaded and verified before any score. No intermediate checkpoint was scored or selected.
- **Seed agreement:** the two training seeds of each arm agree within 4% on training loss.

## 4. Evaluation

**Search.** Seeded S3 best-first search ([evaluation.md](evaluation.md) §1), identical in every cell:
- 8 expansions;
- k = 8 sampled tactics per expansion, at temperature 1;
- re-expansion penalty 2;
- harness v2 prefix states with the restart guard;
- 10 s per tactic and 1,800 s per theorem;
- a generation cap of 192 code points per tactic, the training limit.

Cumulative solves at 1, 2, 4 and 8 expansions come from the same search.

**Panels.** miniF2F Valid (244) and Test (244), scored separately and never pooled. They ran in miniF2F's own pinned environment, Lean v4.24.0 with Mathlib `f897ebcf`. Goal rendering was byte-identical to the training environment on non-benchmark fixtures (Zahedi check-in 593).

**Verification.** A proof counts only if:
- a cold full-file Lean check of the original statement with the proof spliced in succeeds;
- the proof contains no `sorry`, `admit` or `native_decide`;
- it adds no axioms.

A search that closes the goal but fails this check counts as a verification failure, not a solve.

**Seeds.** There were two search seeds, 41 then 42, under the deterministic per-theorem seeding rule. Seed 41 covered every model before seed 42 started. The plan was fixed before any score (owner scoring order, director `2026-12-28_programme_c_pretrained_evaluation.md`).

**Coverage.** All 48 cells are complete: 244 of 244 attempted in each. There were 0 infrastructure errors and 0 per-theorem clock expiries.

**PutnamBench.** It was dropped by owner decision on 28 December (director `4b19657`). The reason was 0 verified proofs in more than 1,400 attempts. Its partial aggregates are in the evaluation record. They enter no contrast.

## 5. Results

### 5.1 Totals per panel and search seed

Each row sums the 12 checkpoints, so the denominator is 2,928 searches.

| panel | search seed | verified | rate | closed in search | verification failures | tactic timeouts | verified @1 / @2 / @4 |
|---|---:|---:|---:|---:|---:|---:|---|
| Valid | 41 | 495 | 16.9% | 534 | 39 | 86 | 251 / 309 / 384 |
| Valid | 42 | 510 | 17.4% | 549 | 39 | 89 | 226 / 316 / 396 |
| Test | 41 | 480 | 16.4% | 527 | 47 | 96 | 236 / 317 / 389 |
| Test | 42 | 467 | 15.9% | 517 | 50 | 93 | 213 / 277 / 356 |

### 5.2 Per architecture

Verified solves out of 244 at eight expansions. There are four runs per architecture and panel: 2 training seeds × 2 search seeds, or 976 searches. The rate is the mean of the four runs, not a union of their proofs.

| architecture | panel | training seed 1 (search 41 / 42) | training seed 2 (search 41 / 42) | mean | rate | mean verified @1 / @2 / @4 / @8 | verification failures | tactic timeouts |
|---|---|---|---|---:|---:|---|---:|---:|
| R-LN-21M | Valid | 46 / 53 | 41 / 40 | 45.00 | **18.4%** | 18.5 / 26.75 / 33.5 / 45 | 7 | 29 |
| D8-42M | Valid | 44 / 42 | 43 / 44 | 43.25 | 17.7% | 19.5 / 26 / 33.25 / 43.25 | 13 | 38 |
| D4-42M | Valid | 43 / 39 | 42 / 42 | 41.50 | 17.0% | 23 / 28 / 33 / 41.5 | 9 | 23 |
| R-LN-42M | Valid | 42 / 50 | 38 / 34 | 41.00 | 16.8% | 18.75 / 24 / 32.5 / 41 | 17 | 30 |
| G4-42M | Valid | 40 / 39 | 41 / 44 | 41.00 | 16.8% | 19.75 / 25.75 / 32 / 41 | 17 | 24 |
| D8-84M | Valid | 42 / 41 | 33 / 42 | 39.50 | 16.2% | 19.75 / 25.75 / 30.75 / 39.5 | 15 | 31 |
| R-LN-21M | Test | 44 / 45 | 50 / 44 | 45.75 | **18.8%** | 22.5 / 28.25 / 36 / 45.75 | 10 | 47 |
| R-LN-42M | Test | 45 / 37 | 42 / 46 | 42.50 | 17.4% | 19.75 / 27 / 32.75 / 42.5 | 27 | 23 |
| D8-42M | Test | 36 / 36 | 43 / 42 | 39.25 | 16.1% | 17.25 / 23 / 30.5 / 39.25 | 18 | 30 |
| G4-42M | Test | 42 / 39 | 38 / 34 | 38.25 | 15.7% | 18.5 / 24.25 / 30 / 38.25 | 11 | 34 |
| D4-42M | Test | 30 / 39 | 43 / 40 | 38.00 | 15.6% | 17.75 / 24.25 / 30.75 / 38 | 12 | 34 |
| D8-84M | Test | 32 / 32 | 35 / 33 | 33.00 | **13.5%** | 16.5 / 21.75 / 26.25 / 33 | 19 | 21 |

**Budget.** Every arm roughly doubles its solves between one and eight expansions, and none has flattened by eight. Arm order at one expansion differs from the order at eight. D4-42M is first on Valid at one expansion and third at eight. The 32-expansion extension (follow-up A) will show where these curves go.

### 5.3 Contrasts

Point estimates are in points of the 244-problem panel, left minus right, with both search seeds. Science's record gives the same values.

**About the interval.** The 90% interval is the protocol's panel-conditional design with seeds random ([protocol_prereg_draft.md](protocol_prereg_draft.md) §5, item 3):
- **Arm level:** each arm's two training-seed means are averaged over search seeds.
- **Spread:** the spread between them is pooled over the six arms, giving 6 degrees of freedom.
- **Contrast:** its SE is that pooled SD, and the interval uses t(6) = 1.943.
- **Pooled SD:** 4.16 solves (1.70 points) on Valid and 3.30 solves (1.35 points) on Test.

The interval covers training-seed and search-seed noise on these 244 problems. It does not cover the sampling of the problems themselves. It is not the preregistered McNemar test. Read it as descriptive.

| contrast | Valid | Valid 90% interval | Test | Test 90% interval | Test, seed 41 / seed 42 |
|---|---:|---|---:|---|---|
| H1 R-LN-21M − D8-42M | +0.7 | [−2.6, +4.0] | **+2.7** | [+0.0, +5.3] | +3.1 / +2.3 |
| H2 R-LN-42M − D8-84M | +0.6 | [−2.7, +3.9] | **+3.9** | [+1.3, +6.5] | +4.1 / +3.7 |
| H3 R-LN-42M − D4-42M | −0.2 | [−3.5, +3.1] | +1.8 | [−0.8, +4.5] | +2.9 / +0.8 |
| H4 G4-42M − D4-42M | −0.2 | [−3.5, +3.1] | +0.1 | [−2.5, +2.7] | +1.4 / −1.2 |
| H5 D8-42M − D4-42M | +0.7 | [−2.6, +4.0] | +0.5 | [−2.1, +3.1] | +1.2 / −0.2 |
| H6 = H2 − H1 (exploratory) | −0.1 | SE 2.4 | +1.2 | SE 1.9 | |

**Reading:**
- **H1 and H2 on Test.** Both training seeds of R-LN-21M score above both training seeds of D8-42M: mean 44.5 and 47.0 against 36.0 and 42.5. The same holds for R-LN-42M (41.0, 44.0) against D8-84M (32.0, 34.0). The H2 interval lies above zero. The H1 interval just touches zero.
- **H1 and H2 on Valid.** The training seeds overlap. R-LN-42M's two Valid seeds differ by 10 problems: 46.0 against 36.0.
- **The Test-only pattern.** It could be a real effect that Valid is too noisy to show, or noise in the Test panel itself. These data cannot separate the two.
- **H3–H5.** No contrast separates on either panel. H4 and H5 change sign between search seeds on Test.
- **Non-inferiority (H1, H2).** The protocol defined its margin on the 710-theorem development panel (5/710, about 0.7 points). It set no miniF2F margin, so this report makes no non-inferiority claim. For reference, every lower bound clears −0.7 points on Test, and none does on Valid.

### 5.4 Training loss and proofs

Lower training loss did not mean more verified proofs:
- **Training loss:** D8-84M fits the training data best, at 0.091. The R-LN arms fit it worst, at 0.222 and 0.293.
- **Ranking:** on Test the ranking by solve rate is nearly the reverse of the ranking by training loss.

The losses are in-sample on repeated data, with no validation slice. The gap could reflect memorization that does not transfer to competition problems, or the architectures themselves. This design does not separate the two.

### 5.5 Noise at 42M

The protocol estimated the training-seed SD beyond search noise at 1.6 solves, from 5M models. It planned to re-estimate it at 42M. From these 48 runs:

| panel | search-seed SD per run | training-seed SD beyond search |
|---|---:|---:|
| Valid | 3.2 solves | 3.5 solves |
| Test | 3.1 solves | 2.4 solves |

Training seeds matter more at 42M than at 5M. With two training seeds per arm, a contrast of 3 to 4 points is about the smallest these panels can resolve. The protocol's own power analysis predicted that H1 would most likely come out inconclusive with this design.

### 5.6 Failures and cost

**Verification failures:**
- **Rate:** 78 on Valid and 97 on Test, or 8.2% of the 2,127 searches that closed their goal.
- **Cause:** they are the known false-close class, where a goal closes in the incremental session but a cold check rejects it (Zahedi check-in 603). They are not solves.
- **By arm:** R-LN-42M has the most, 17 and 27; R-LN-21M has the fewest, 7 and 10.

**Tactic timeouts:**
- **Count:** 175 on Valid and 189 on Test.
- **What they are:** the 10 s per-tactic limit. A timeout removes a candidate, not a search.

**Cost:**
- **Wall time:** the whole evaluation ran from 28 December 14:24 to 29 December 07:59 CET, on shared L40S cards. That includes PutnamBench until it was dropped.
- **CPU:** the run used 269.7 CPU-hours of a 400-hour ceiling.
- **Wall per cell:** about 3,100–7,100 s on average per arm, with up to three workers per card.
- **Slowest arms on average:** R-LN-42M and D8-84M, both 8 block applications at width 896. R-LN-21M ran about as fast as the dense 42M arms.

## 6. What this result can and cannot say

### 6.1 Exposure

**The training data was not screened against miniF2F.** The owner's direct-pretraining order removed every screen for these 12 fits. miniF2F is not part of Mathlib, but overlap with the training pairs is unknown. Under protocol Amendment A, every score for these models is therefore labelled **potentially exposed and descriptive**. The scores compare architectures on the same material. They do not establish generalization to unseen problems.

### 6.2 What changed from the protocol

- **Panels.** The protocol's primary endpoint, H1 on the 710-theorem development panel and later on LVR-Chrono, was never scored. The owner's scoring order limited this comparison to the benchmark panels. So the protocol's "secondary" miniF2F evaluation is the only proving result for these models.
- **Seeds.** There were two search seeds, not the four the protocol recommended.
- **Tactic length.** The generation cap was 192 code points instead of 160, to match the training chunk length. This was fixed before any score and applied in every cell.

### 6.3 Not in this record

- **Paired tests.** The preregistered exact McNemar test per search seed needs per-target counts of discordant pairs. Zahedi reports these as aggregates only; they are pending.
- **Symbolic baseline.** No symbolic-only baseline ran on miniF2F, so this report gives no beyond-symbolic count.
- **Problem-level results.** Results for individual problems stay private.

### 6.4 Scope

- **Sources:** one data source, Mathlib v0.3.2.
- **Training:** one learning rate and the pass-4 checkpoint.
- **Search:** one budget of 8 expansions.
- **Recipe:** the R-LN recipe combines sharing, carried LayerNorm and stochastic depth. This design cannot separate their effects.

## 7. Continuing separately

These items are reported separately and do not change the numbers above:
- **Follow-up A** (Zahedi) runs the same searches to 32 expansions, for targets unsolved at 8, under the exact-prefix property. It started on Valid seed 41 after its prefix-fidelity probe passed 50 of 50 targets (check-in 707).
- **Discordant-pair counts** for H1–H5, per panel and search seed (Zahedi). They give the exact McNemar tests.
- **Expert iteration (C1)** starts from D8-42M and R-LN-21M (Prover-Euler). It reports on miniF2F Valid against a matched control.

## Sources

- Cell-level aggregates, each with its source commit: [v032_pretrained_evaluation.csv](v032_pretrained_evaluation.csv).
- Progress record: [v032_pretrained_evaluation.md](v032_pretrained_evaluation.md).
- Training table: [v032_training_table.md](v032_training_table.md).
- Protocols: [protocol_final_v032.md](protocol_final_v032.md) and [protocol_prereg_draft.md](protocol_prereg_draft.md).
- Search: [evaluation.md](evaluation.md).
