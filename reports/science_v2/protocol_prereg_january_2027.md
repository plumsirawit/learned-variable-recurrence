# January 2027 preregistration for LVR-Prover

**Frozen 1 January 2027 · Georgie · before January miniF2F Valid scoring**

Plum approved the [operative specification](../handoff/notes_from_director/2027-01-01_january_training_spec.md) at 15:47 CET on 1 January. Eigen published it at 15:50 CET in `f04db444`. The pre-evaluation erratum in `97deef29` clarifies auxiliary weight decay and the training schedule in §3. The [standing rules in §7](../handoff/2026-12-31_dante_director_handoff.md) remain in force. Earlier programme drafts and pilot decision thresholds do not carry over.

The primary outcome is a cold-verified proof on **miniF2F Valid at 32 expansions**. Six pretrained models provide two architecture contrasts and, after posttraining, three within-arm comparisons. The recipe selection experiment uses a separate confirmation panel.

## 1. Comparisons and analysis

Use **Lean `4.37.0-rc2` / Mathlib `0c200c9b` / driver v2 `e7ca8fc1…`** throughout. Only a cold-verified proof counts as a solve. A search closure alone earns no credit. Keep driver-v1 and driver-v2 counts separate.

Score all 244 eligible Valid problems for both training seeds of every arm, before and after posttraining. Report cumulative verified solves and rates at **`B = 8, 16, 32`**. The primary budget is **`B = 32`** for every row below. The earlier budgets describe the search curve.

| Contrast | First model | Paired comparator | What is held fixed |
|---|---|---|---|
| H1 | Pretrained `R-LN-inj-202M` | Pretrained `D8-403M` | Compute, width and executed evaluation depth |
| H3 | Pretrained `R-LN-inj-202M` | Pretrained `D4-202M` | Parameter count and width |
| Recurrent lift | Posttrained `R-LN-inj-202M` | Its pretrained parent | Arm and seed |
| D4 lift | Posttrained `D4-202M` | Its pretrained parent | Arm and seed |
| D8 lift | Posttrained `D8-403M` | Its pretrained parent | Arm and seed |

Pair by problem and training seed within each contrast. Pool both seeds for **244 × 2 = 488 pairs per contrast**. Let `a` count first-model-only solves and `b` comparator-only solves. Report the difference in percentage points as `100 × (a − b) / 488`. Use **paired exact McNemar** on the discordant pairs, with `a` conditional on `a + b` distributed as `Binomial(a + b, 0.5)` under the null. Report each contrast separately. The specification sets no additional pass threshold or non-inferiority margin.

| Panel | Eligible / total | Use |
|---|---:|---|
| miniF2F Valid | 244 / 244 | Primary comparisons above |
| miniF2F Test | 242 / 244 | **Sealed** until release. Run once on final frozen pretrained and posttrained release models only, for confirmation. |
| PutnamBench | 652 / 672 | Release-only diagnostic on final posttrained models only |

Keep miniF2F, PutnamBench and the 710-problem dev panel out of training and expert iteration (EI) acquisition. Publish only aggregates and approved documentation. Keep per-item outputs, traces, private keys and checkpoints off public git.

## 2. Corpus and sampling

Use **LVR-FormalMath v0.6.1** (`plumsirawit/LVR-FormalMath-v0.6.1`). The sealed release passed the deep audit (`27106004`, zero defects). The corpus repository `proto-lean-corpus` is pinned at `1c73187`. The SHA-256 digest of `SHA256SUMS` is `495f2ac44c023b788a179140036dc921b85a6824386284313c5be9d61add781a`. Preserve `v0.6@65426d5b` unchanged.

Train only on the 11 permissive configurations below. Exclude `nemotron_cc_by_sa` (CC-BY-SA-4.0) throughout. Datasets retain upstream licences and pretrained and posttrained weights are intended for permissive release (MIT or Apache-2.0).

1. Read inline columns directly, with no `--overlay`. Exclude `numina_competition_family_holdout == True` (697 clusters across 605 families). Treat legacy `mathlib` nulls as false. Retain protected-panel checks even though the release has zero matching rows.
2. Use ATOM v1.1 with `V = 377`, `GOAL_MAX = 1,200` and `TAC_MAX = 192` characters. Preserve the target. When trimming context, omit the two-character omission marker if `len(target) + 2 > 1,200` (`db01ae72`).
3. Within each configuration use square-root family weighting. Count duplicate inlined helpers by `decl_body_sha256` once per family, preserve `original_family_size` for `computational_certs` and sample `mathlib` training rows uniformly. Use `computational_certs` for supervision only and exclude it from EI statement pools.
4. Across configurations let `C_s` be the post-filter unique supervised character count. Allocate **`T = 4,040,000,000` tactic + EOS characters per run** by `C_s^0.75` water-filling with `--cap 4`. Each source receives at most `4 × C_s` characters. Use the exact `cap_4.shares` in [January_source_mix_v061.json](followons/January_source_mix_v061.json) at `c932a063`. The table displays rounded values.

| Permitted configuration | Supervised share | Average passes |
|---|---:|---:|
| `goedel_v2` | 61.6321% | 1.893 |
| `stp_lean` | 13.6743% | 3.127 |
| `nemotron_cc_by` | 11.1712% | 3.345 |
| `lwm_filtered` | 7.8463% | 3.763 |
| `numina` | 2.1217% | 4.000 |
| `mathlib` | 1.1173% | 4.000 |
| `research_libs` | 0.7986% | 4.000 |
| `formalpedia_core` | 0.7413% | 4.000 |
| `workbook` | 0.4871% | 4.000 |
| `left_to_solve` | 0.4054% | 4.000 |
| `computational_certs` | 0.0048% | 4.000 |

The 1,768,537,080 unique supervised characters imply 2.28 average passes per run, about 20 characters per parameter for the 202M arms and 10 for the 403M arm. Estimated `k_mix ≈ 9.38`. Before Wave 1, Apex confirms the immutable Euler PROJECT root and Eagle regenerates `aux_v061_cap4` there using the exact shares to obtain the production data fingerprint, weighted mean lengths, dev sample and `k_mix`.

## 3. Models and pretraining

Run seeds **1 and 2** for each arm with identical global batch size and supervised budget. All six models are character-level causal Transformers with pre-LN blocks, RoPE, causal SDPA, GELU feed-forward layers and tied embedding and LM head. Use `d = 2048`, `h = 16`, head dimension `128`, `f = 4d = 8192` and no activation checkpointing.

| Arm | Parameters | Unique blocks | Executed depth at evaluation |
|---|---:|---|---:|
| `R-LN-inj-202M` | 202.1M | 1 prelude, 2 shared core, 1 coda | 8 |
| `D4-202M` | 202.1M | 4 dense | 4 |
| `D8-403M` | 403.5M | 8 dense | 8 |

The recurrent core applies `H[t+1] = LN_c(R(H[t] + gamma * H[0]))` with `gamma` initialized to zero. For nominal `r̄ = 3`, draw `r = min(6, 1 + Poisson(2))` from a separate RNG stream during training (`E[r] = 2.978`). Evaluate at fixed `r = 3`.

| Parameter group | Optimizer | Peak learning rate | Settings |
|---|---|---:|---|
| 2D block weight matrices | Muon | `0.01` | Nesterov momentum `0.95`, five `fp32` Newton–Schulz steps, decoupled weight decay `0.01`, spectral scaling `max(1.0, fan_out/fan_in)**0.5` |
| 2D non-block weights and 1D parameters | Auxiliary AdamW | `3e-4` | Betas `(0.9, 0.95)`, `wd = 0.01` on 2D non-block weights (embeddings) and `wd = 0.0` on 1D parameters (LayerNorm scales, biases, `gamma`) |

Use `2,000` steps of linear warmup and cosine decay to `0.1×` each peak learning rate. The full 4.04B-character schedule spans `131,655` steps at global batch `1,024`. Use `bf16` autocast, `fp32` master weights and no GradScaler. Compute whole-batch character-weighted cross-entropy on tactic and EOS positions only. Clip the global gradient norm at `1.0`. The [M1 decision](followons/M1_muon_decision_analysis.md) (`58b04e0e`) and width-2048 grid (`4e1dc8e4`) fix the optimizer choice across arms.

**Stop and report immediately** on any NaN/Inf or sustained loss divergence. At every evaluation checkpoint log `grad_norm` and `grad_norm_max`, plus `gamma_l2`, `gamma_max` and the relative recurrent step at `r = 3` where applicable.

Retain the last three scheduled checkpoints per run. **Average their weights** for evaluation and the posttraining parent. Save the final checkpoint’s optimizer state alongside its weights.

## 4. Execution and contingencies

Use Euler Slurm `-A ls_math`, at most 16 GPUs, four CPU cores per node and a per-job rendezvous port. Keep world size fixed within each run. Use the same global batch across all six runs by halving gradient accumulation for two-node DDP relative to one node.

- **Wave 1** uses eight nodes, with two nodes and four GPUs per run. Start both seeds of R-LN-inj and D8. Verified scaling was 1.94× (`c63c7025`). Estimates are 83.5 and 85 hours per run respectively, within a single `gpuhe.120h` allocation.
- **Wave 2** starts both D4 seeds as soon as the first two Wave 1 runs finish, around day 3.5. Use two nodes per run if scaling holds at **≥1.7×** (about 50 hours, finish around day 5.6). Otherwise use one node per run (about 92 hours, finish around day 7.3).
- If submitted two-node jobs face materially longer waits than single-node jobs, Eagle may switch remaining **unstarted** runs to one node each, preserving global batch and hyperparameters. The fallback host for sustained queue contention threatening the schedule is `bellow` at I-MATH UZH.
- Defer non-urgent evaluations until Wave 1 completes. Spare nodes may then start Valid scoring under §1. Estimated pretraining completion is around 7 January on the faster schedule.

## 5. Posttraining decision

The planned posttraining window is approximately 7–24 January. Apply the selected recipe to all six parents. Compare each resulting model with its own averaged parent as specified in §1.

**Default to `B2_ei_atomrep`** under the [frozen fallback, §B](../handoff/notes_from_director/2026-12-31_january_sizing_and_posttrain_fallback.md), with January’s corpus and recurrence settings.

- Collect one round of best-first search at `B = 32` under the §1 pins. Use at least 2,048 eligible training statements from §2, excluding protected panels and all five certificate families. Accept only cold-verified pairs.
- Each batch contains 16 shuffled cold-verified EI pairs and 48 replay rows from the model’s own ATOM v1.1 pretraining mix. Exclude ALL-view fragments.
- Start fresh AdamW moments on the last-three average. Run 512 deterministic updates at peak `1e-5` with 64 warmup, 384 flat and 64 cooldown steps. Use whole-batch character-weighted cross-entropy, global gradient clipping at `1.0`, `bf16` autocast and `fp32` master weights. Retain the pretraining depth distribution for training and `r = 3` for recurrent search.

**Promotion rule.** Robert’s `reports/robert/POSTTRAIN_RECIPE.md` is due **8 January 2027 at 23:59 CET**. Study 6 (`robert-ei`, `reports/robert/PHASE2_PLAN.md` at `f45474ae`) locks one candidate, including its hyperparameters, collection budget, replay mix, optimizer and optional components, before confirmation. Promote it if and only if it beats **both** `B2_ei_atomrep` and the matched replay-only control `R0` on **`fresh_512` at `B = 32`** under Study 6 multi-seed confirmation. If no candidate clears this rule, retain the fallback. Study 6 also reports the untouched `fresh_384` subset and checks Euler feasibility within the January window. January Valid scores do not select the recipe.
