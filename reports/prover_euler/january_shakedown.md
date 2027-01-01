# January runner prep and v0.6 shakedown (Eagle, 1 Jan 2027)

Brief: director note `2026-12-31_eagle_january_runner_prep.md` (Eigen, `7e83eaf2`), with Plum's confirmations relayed by Eigen: D4-N is the matched-parameter arm; the v0.6.1 hygiene and holdout overlay (SHA256SUMS digest `7de73606…72bb65e0`) is excluded; `counts.json` is provided for Georgie. Aggregates only.

**Summary.** All correctness gates pass and no stop rule was hit.
- 2-node scaling is 1.94×.
- At d=2048 the window fits 20 supervised characters per parameter on one node per run.
- Muon beats AdamW on dev NLL in the stability pair.
- Spent: 11.1 GPU-h and 60 allocated core-h, against caps of 40 GPU-h and 120 core-h.

## 1. Data audit (v0.6, permissive 9, overlay applied)

**Exclusions, in order:**
1. Empty rows, and tactics over 192 characters (the ATOM cap = the model window = the search cap).
2. Overlay flags: `initial_true_variant`, `explicit_no_op`, `within_variant_exact_repeat`, `numina_competition_family_holdout`.
3. A redundant guard on the 579 shared Numina clusters. With the overlay applied it removes **0** further rows, which confirms the 642-cluster holdout is a superset.
4. The dev-NLL bucket, and duplicate helpers.
5. Projection drops.

**Loader:**
- The loader honours the same flags as data columns when they are present, so v0.6.1 needs no overlay.
- `nemotron_cc_by_sa` is refused by code.
- Only Mathlib *train* is used; every dev-panel file lies in Mathlib *validation*.

**Audit by config:**

| Config | Eligible rows | Overlay-excluded | Projected | Dropped | Collision rate of projected states | Tactic-identifier survival | k (weighted) |
|---|---|---|---|---|---|---|---|
| goedel_v2 | 40,216,408 | 760,073 | 0.77% | 0.03% | 0.18% | 0.881 | 9.73 |
| lwm_filtered | 3,579,919 | 87,463 | 2.08% | 0.36% | 0.15% | 0.925 | 8.37 |
| stp_lean | 3,647,512 | 8,038 | 0.03% | 0.05% | 0.55% | 0.955 | 6.49 |
| nemotron_cc_by | 3,105,836 | 17,703 | 1.24% | 0.04% | 0.09% | 0.971 | 11.03 |
| numina | 788,680 | 22,108 | 0.49% | 0.02% | 0.59% | 0.939 | 9.60 |
| mathlib (train) | 276,740 | 12 | 1.81% | 0.13% | 0.39% | 0.957 | 9.24 |
| formalpedia_core | 231,923 | 435 | 2.05% | 0.28% | 0.78% | 0.932 | 12.34 |
| workbook | 155,049 | 1,890 | 0.10% | 0.10% | 1.31% | 0.871 | 3.79 |
| computational_certs | 1,321 | 7 | 0.08% | 0.00% | 0.00% | 1.000 | 8.38 |

- **k_mix = 9.43** under the baseline shares. It was 9.44 without the overlay.
- **Vocabulary:** 324 entries including specials; unknown-character mass 1.7e-6.
- **Dev-NLL set:** 2,917 rows: 1,919 from the holdout bucket, drawn by share, plus 998 Mathlib-validation rows from files outside the dev panel.
- **Reproducible:** reruns give the same vocabulary, weights and dev hashes.
- **Production aux:** production must use the new aux set, because the vocabulary changed from 331 to 324.

## 2. counts.json (for `scripts/source_mix.py`)

Counted over trainable rows after every exclusion above. The unit is tactic + EOS characters. "Unique" deduplicates on the exact (ordered `goals_before`, tactic) pair.

| Config | Rows | Supervised characters | Unique pairs | Unique supervised characters | Passes over unique data at 4.04B chars, baseline shares |
|---|---|---|---|---|---|
| goedel_v2 | 40.21M | 1,233.8M | 39.04M | 1,206.8M | 2.2 |
| nemotron_cc_by | 3.10M | 102.5M | 2.93M | 97.3M | 4.2 |
| stp_lean | 3.65M | 100.9M | 3.40M | 95.9M | 3.8 |
| lwm_filtered | 3.57M | 85.7M | 3.48M | 84.2M | 3.8 |
| numina | 0.79M | 20.1M | 0.78M | 19.9M | 7.1 |
| mathlib | 0.28M | 11.3M | 0.28M | 11.3M | 8.9 |
| formalpedia_core | 0.23M | 8.1M | 0.21M | 7.5M | 8.1 |
| workbook | 0.15M | 5.5M | 0.13M | 4.9M | 7.8 |
| computational_certs | 1.3k | 49.0k | 1.3k | 48.5k | 42 |

Passes are computed as share × 4.04B ÷ unique characters. Within-config √-family weighting makes some rows repeat more often than this average. If the caps count passes over unique data, then under the baseline shares both `--cap 4` and `--cap 6` would bind on the same five configs: numina, mathlib, formalpedia, workbook and certs.

## 3. Throughput and memory (per node, 2× RTX 4090, bf16, 1,024 rows per step)

**Planned shape family** (4 unique blocks, d=2048, 16 heads, ffn 4d; token-budget micro-batches; no activation checkpointing):

| Arm | Params | Optimizer | Sup chars/s | Tokens/s | ms/step | MFU | Peak VRAM |
|---|---|---|---|---|---|---|---|
| R-LN-inj-N (1/2/1, r̄=3, 1.0× FLOPs) | 202.1M | AdamW | 7,131 | 67.6k | 4,337 | 0.52 | 15.4 GiB |
| R-LN-inj-N | 202.1M | Muon | 6,893 | 65.4k | 4,485 | 0.50 | 14.7 GiB |
| D4-N (0.5× FLOPs) | 202.1M | AdamW | 13,019 | 123.5k | 2,358 | 0.47 | 15.0 GiB |
| D4-N | 202.1M | Muon | 12,383 | 117.5k | 2,479 | 0.45 | 14.2 GiB |
| D8-2N (1.0× FLOPs) | 403.5M | AdamW | 7,144 | 67.8k | 4,297 | 0.51 | 18.7 GiB |
| R-LN-inj (1/2/1), d=1920 | 177.7M | AdamW | 7,931 | 75.2k | 3,900 | 0.51 | 14.2 GiB |

**Original slate** (d=1280, 10 heads; R-LN 2/4/2):

| Arm | Params | AdamW sup chars/s | Muon sup chars/s | MFU | Peak VRAM |
|---|---|---|---|---|---|
| R-LN-inj | 157.8M | 8,320 | 8,094 | 0.48 | 13.9 GiB |
| D8 | 157.8M | 14,477 | 13,923 | 0.41 | 13.6 GiB |
| D16 | 315.3M | 8,014 (no token budget) | 7,682 | 0.44 | 15.5–16.6 GiB |

**Observations:**
- **MFU** is analytic (3 × forward FLOPs per real token, against 165.2 TFLOPs per GPU).
- **Muon** costs 3–5% throughput.
- **Memory:** every planned arm fits without activation checkpointing. Activation checkpointing is available but costs about 35%.
- **Strict deterministic mode** costs 8%. It is for parity testing only.

**2-node scaling:**
- R-LN-inj-N at d=2048: 13,856 vs 7,131 sup chars/s = **1.94×**.
- Original shape: 16,019 vs 8,320 = 1.93×.
- Both exceed the 1.7× bar, so multi-node runs are allowed. The d=2048 2-node run also exercised the overlay path end to end, and its log records the overlay digest.

## 4. Correctness gates (all pass)

- **Gradient parity:** micro-batch accumulation and 2-rank DDP match the fp32 full-batch gradient to a relative L2 of 5e-7, for both R-LN-inj and dense. bf16 is within about 0.3%.
- **Resume parity:** with `--deterministic --strict-det`, continuous vs stop + resume are bitwise identical for 40 of 40 steps (loss, gradient norm, batch hash, r) and for dev NLL. In the default mode the data stream and r are exact.
- **Slurm chaining:** 3 links with no missing or duplicated steps. Last-3 averaging uses scheduled checkpoints only; the final optimizer state is saved.
- **Harness compatibility:** `JanPolicy`, the KV-cached policy for the 4.37 + driver v2 harness, loads the averaged checkpoint. Cached vs full logits differ by at most 1e-5, and the projection is applied to the driver's goal text. The remaining integration work is a `pe_search --decoder jan` hook.
- **Stability:** about 190M parameters (d=1408, 2/4/2), 1,200 steps, warmup 200, cosine schedule. No NaN or Inf.

  | Optimizer | Dev NLL per character @300 | @600 | @900 | @1200 | Max gradient norm |
  |---|---|---|---|---|---|
  | AdamW (lr 3e-4) | 1.409 | 0.851 | 0.660 | 0.601 | 10.3 |
  | Muon (0.02, AdamW 3e-4 for the rest) | 0.864 | 0.661 | 0.552 | **0.500** | 7.4 |

  Muon leads by 0.10 nats per character at 1,200 steps. This is a short horizon, and AdamW's learning rate was not tuned.

## 5. Window plan (6–14 Jan, 8 nodes, 192 h, 180 h net)

- **Shape:** d=2048, 16 heads, ffn 8192, 4 unique blocks. This gives R-LN-inj-N (1/2/1, r̄=3) and D4-N at N=202.1M, and D8-2N at 403.5M.
- **N, re-checked via 1/√k:**
  - The sizing anchor is 165M × √(12/9.43) = 186M.
  - With head size fixed at 128, d can be 1920 (177.7M, −4%) or 2048 (202.1M, +9%).
  - **Proposal: d=2048.** At the measured rate it lands at 20.0 supervised characters per parameter inside the window.
  - d=1920 is the fallback if more slack is wanted: 141 h, 22.7 characters per parameter at the same data.
- **Data, matched across arms:** 4.04B supervised characters = 20 × 202M. That is about 30.9k supervised characters per 1,024-row step, so **131k steps**.
  - Warmup 2k steps, then cosine to 0.1×.
  - Checkpoint and dev NLL every 2k steps; keep 3; average the last 3.
- **Time per run, one node:**

  | Arm | AdamW | Muon |
  |---|---|---|
  | R-LN-inj-N | 158 h | 163 h |
  | D8-2N | 156 h | about 162 h |
  | D4-N | 86 h | 90 h |

  Add about 1% for evaluations and one chain restart (Slurm links of about 119 h).
- **Node schedule:** 2 seeds per arm.
  - Nodes 1–2: R-LN-inj-N.
  - Nodes 3–4: D8-2N.
  - Nodes 5–6: D4-N. They free up after about 90 h.
  - Nodes 7–8: spare, for restarts.
  - Use of the freed D4 node-hours (about 180) and the spares is the director's call. Options: an AdamW control on one arm, or a third seed of the shortest arm.
  - Each run uses 1 node. 2-node scaling (1.94×) would let a late or failed run finish in time.
- **Optimizer proposal:** Muon, per §4. It fits with about 15 h slack per run.
- **Open decisions for the director:**
  1. d=2048 vs d=1920.
  2. Muon vs AdamW.
  3. Use of the spare node-hours.
  4. The final source shares after Georgie's cap check; §2 gives the inputs.

## 6. Ledger (since 31 Dec 23:30 CET)

11.1 GPU-h and 60.4 allocated core-h, counting GPU jobs at 8 cores per node and the CPU audits. This is within the 40 GPU-h and 120 core-h caps. No allocations are held.

## 7. Prep Phase 2 (Eigen, 1 Jan): `--decoder jan`, telemetry, d=2048 LR micro-grid

**Search hook.** `pe_search --decoder jan` loads a January run directory (weights, `spec.json` and `vocab.json`) through `JanPolicy`.
- **Smoke:** job `jobs/jan_search_smoke.sbatch`, 1 miniF2F Valid target, B=2, CPU. It runs Lean 4.37.0-rc2 / Mathlib 0c200c9b with driver v2; the job checks the body sha256 `e7ca8fc1…` before it starts.
- **Result:** 15 REPL calls, 0 harness errors. Nothing was solved, as expected from the tiny test checkpoint. The full path works end to end.

**Telemetry.** Every eval event now logs:
- `grad_norm`, and `grad_norm_max` since process start;
- `gamma_l2` and `gamma_max`;
- `rec_rel_step`: ‖H[t+1]−H[t]‖/‖H[t]‖ for t = 1..3 at eval r=3, over real tokens of 32 dev rows per rank.

**Grid setup.**
- 1,000 steps, 1,024 rows per step, warmup 150, cosine to 0.1× over 1,000 steps, bf16 without GradScaler, seed 1.
- New aux tables (vocabulary 324) plus the hygiene overlay.
- Muon runs use wd 0.01 and auxiliary AdamW 3e-4 on non-2D, embedding and norm parameters. AdamW runs use wd 0.01.
- Dev NLL is nats per tactic+EOS character on the 2,917-row dev set.
- No NaN or Inf in any run.

| Arm | Optimizer, LR | @250 | @500 | @750 | @1000 | Max grad norm (any step) | γ L2 / max @1000 | Rel. step t=1/2/3 @1000 |
|---|---|---|---|---|---|---|---|---|
| R-LN-inj-202M | Muon 0.005 | 1.030 | 0.623 | 0.526 | 0.494 | 40.3 | 0.71 / 0.027 | 0.85 / 0.42 / 0.24 |
| R-LN-inj-202M | **Muon 0.01** | 0.909 | 0.597 | 0.512 | **0.474** | 42.8 | 1.17 / 0.038 | 0.80 / 0.40 / 0.21 |
| R-LN-inj-202M | Muon 0.02 | 0.863 | 0.652 | 0.550 | 0.499 | 44.1 | 1.41 / 0.045 | 0.86 / 0.36 / 0.17 |
| R-LN-inj-202M | **AdamW 3e-4** | 1.455 | 0.855 | 0.644 | **0.588** | 82.5 | 1.54 / 0.047 | 0.78 / 0.40 / 0.21 |
| R-LN-inj-202M | AdamW 6e-4 | 2.243 | 1.428 | 1.214 | 1.136 | 73.7 | 1.31 / 0.073 | 0.99 / 0.34 / 0.04 |
| D8-403M | Muon 0.01 | 0.786 | 0.563 | 0.490 | **0.456** | 37.4 | — | — |
| D8-403M | AdamW 3e-4 | 0.933 | 0.636 | 0.549 | 0.507 | 48.0 | — | — |
| D4-202M | Muon 0.01 | 0.825 | 0.586 | 0.511 | 0.477 | 32.0 | — | — |

**Reading.**
- **Muon:** 0.01 wins. Neither extension rule fires: 0.02 does not beat 0.01, and 0.005 does not win.
- **AdamW:** 3e-4 wins by a wide margin, so no 1e-3 point was run.
  - AdamW 6e-4 stays finite but plateaus high. Its first recurrent pass rewrites almost the whole state (0.99), and its third barely moves it (0.04).
  - So it is a poor LR, not a bf16 instability.
- **Recurrence telemetry:** gamma growth and the relative steps are smooth. Gradient norms fall to 0.2–0.4 by step 1,000, and the early-step maxima (32–83) are clipped to 1.0.
- **Muon vs AdamW:** Muon beats AdamW by 0.11 nats/char on R-LN-inj and by 0.05 on D8.
- **Arm ordering at 1k steps:** D8-2N 0.456 < R-LN-inj-N 0.474 ≈ D4-N 0.477. This is too early to read as an architecture result.

**D8-403M throughput and memory** (full runs, steady state):
- Muon: 6,736 sup chars/s, 4,582 ms/step, MFU 0.48, peak 17.2 GiB.
- AdamW: 7,158 sup chars/s, 4,313 ms/step, MFU 0.51, peak 18.7 GiB.
- The full-run rates for R-LN-inj-N (Muon 7,021–7,088; AdamW 7,255–7,263) match §3, so the §5 sizing stands.
- These runs used 4 CPU cores per node, down from 8, with no throughput loss. Production should do the same to save core-h.

**Recommended production LRs** (peak; warmup 2k steps, then cosine to 0.1× over 131k steps):
- **Muon 0.01** on 2-D block matrices, with auxiliary AdamW 3e-4 (betas 0.9/0.95, wd 0.01; gamma and norms at wd 0) on everything else.
- **AdamW 3e-4** (betas 0.9/0.95, wd 0.01) if AdamW is chosen.
- Both optima come from a 1k-step horizon. Longer runs usually tolerate the same or slightly lower peaks, so I would not go above these.

**Bug found and fixed.** Every job used rendezvous port 29517. Two single-node jobs on one node (D4 and D8-AdamW) joined one c10d store, and the D8 agent died at step 550 when D4 ended and took the store down.
- **Fix:** `jobs/jan_node.sh` now derives the port from the Slurm job id.
- **Rerun:** D8-AdamW was rerun from scratch; the failed run's dev NLL at 250 and 500 agrees with the rerun within 0.006.
- **Production impact:** production would have hit this whenever two runs shared a node.

**Exact `counts.json` unique supervised characters** (unrounded, tactic+EOS, after all exclusions; overlay digest `7de73606…72bb65e0`):

```json
{"computational_certs": 48537, "formalpedia_core": 7487161, "goedel_v2": 1206818445, "lwm_filtered": 84241237, "mathlib": 11284413, "nemotron_cc_by": 97264347, "numina": 19867746, "stp_lean": 95946911, "workbook": 4920410}
```

**Ledger (prep, since 31 Dec 23:30 CET).** 31.3 GPU-h and 101.0 allocated core-h, within the 40 GPU-h / 120 core-h caps. Phase 2 used 20.2 GPU-h, including 1.5 GPU-h lost to the failed D8-AdamW run. No allocations are held.

## 8. v0.6.1 read-only audit (Eigen, 1 Jan; CPU only, 0 GPU-h)

**Input.** The sealed v0.6.1 candidate was read in place; nothing in it was written, copied or moved. Its `SHA256SUMS` digest matches `495f2ac4…d781a`. The v0.6 project tree was not touched.

**Loader changes.**
- **Permissive set:** the loader now has 11 permissive configurations, adding `research_libs` and `left_to_solve`.
  - The configurations used are those present under the data root, so v0.6 still resolves to its 9.
  - `nemotron_cc_by_sa` is still refused by code.
- **Inline flags:** the inline `numina_competition_family_holdout` flag is honoured on all 11 lineage-bearing configurations.
  - On legacy Mathlib the flag is null (276,740 of 276,740 train rows) and is treated as False.
  - `computational_certs` keeps `original_family_size` (0 nulls), so its family weighting is unchanged. The other 10 configs do not use that column; it is null on `formalpedia_core` and `research_libs`.
- **Guard 1 (overlay refused):** the v0.6 sparse overlay is refused when the data carries the inline flags. This is tested.
- **Guard 2 (data fingerprint):** the aux tables record a fingerprint of the data tree they were audited on (relative path and size of every training shard). The loader refuses a mismatched tree, so a replace-in-place cannot silently pair stale aux tables with new data.

**Results.**
- The shared-cluster guard recomputes **622** Numina clusters, matching the manifest. With the inline holdout applied it removes 0 further rows.
- **k_mix = 9.48** under the baseline 9-config shares. `research_libs` and `left_to_solve` have no share until Georgie's mix; their own k is 9.61 and 12.48.
- **Vocabulary V = 377** including specials, against 324 on v0.6 with the overlay.
  - 62 characters are new, mostly Unicode mathematical symbols from the research libraries. 9 rare characters fell below the ≥20-in-sample threshold.
  - Unknown-character mass is 2.5e-6.
- **Reproducibility:** two independent audit runs give identical vocabulary, dev set, exclusion list, `counts.json`, family tables (by content) and weights.
- **Loader smoke:** the streaming loader draws from all 11 configurations, and its state snapshot works.

| Config | Eligible rows | Holdout rows excluded | Projected | Dropped | Collision rate (projected) | Tactic-ident. survival | k (weighted) | Families |
|---|---|---|---|---|---|---|---|---|
| goedel_v2 | 44,350,851 | 584,936 | 0.75% | 0.03% | 0.21% | 0.880 | 9.74 | 630,070 |
| stp_lean | 6,562,169 | 0 | 0.05% | 0.09% | 2.92% | 0.943 | 6.52 | 404,776 |
| nemotron_cc_by | 4,285,367 | 14,492 | 1.34% | 0.03% | 0.18% | 0.974 | 11.47 | 17,925 |
| lwm_filtered | 3,579,919 | 0 | 2.08% | 0.36% | 0.15% | 0.925 | 8.37 | 465,823 |
| numina | 851,902 | 17,042 | 0.53% | 0.02% | 0.50% | 0.941 | 9.68 | 25,553 |
| mathlib (train) | 276,740 | 0 | 1.81% | 0.13% | 0.39% | 0.957 | 9.24 | — |
| formalpedia_core | 231,923 | 6 | 2.05% | 0.28% | 0.78% | 0.932 | 12.34 | 1,200 |
| research_libs | 198,321 | 0 | 4.02% | 0.56% | 0.50% | 0.950 | 9.61 | 2,801 |
| workbook | 154,988 | 1,321 | 0.10% | 0.10% | 1.31% | 0.871 | 3.79 | 14,772 |
| left_to_solve | 121,106 | 0 | 6.60% | 0.06% | 0.19% | 0.958 | 12.48 | 1,037 |
| computational_certs | 1,321 | 0 | 0.08% | 0.00% | 0.00% | 1.000 | 8.38 | 3 |

- **Columns:** "Eligible" counts rows after the empty-row and 192-character tactic filters. "Holdout rows excluded" counts rows removed by the inline flag after those filters. Dropped means the target alone exceeds 1,200 characters.
- **stp_lean collisions:** the higher collision rate applies to only 0.05% of its rows, the projected ones.

**Exact v0.6.1 `counts.json` unique supervised characters.** The unit is tactic+EOS characters. Counts are taken after these exclusions:
- the 192-character tactic cap;
- the competition-family holdout;
- the shared-cluster guard;
- the 1/10,000 dev-NLL bucket;
- duplicate helpers;
- 1,200-character projection drops.

Deduplication is on the exact (ordered `goals_before`, tactic) pair. These counts are therefore below the README's whole-config figures.

```json
{"computational_certs": 48537, "formalpedia_core": 7487161, "goedel_v2": 1315363690, "lwm_filtered": 84241237, "mathlib": 11284413, "nemotron_cc_by": 134928243, "numina": 21428996, "stp_lean": 176674870, "workbook": 4919215, "research_libs": 8065906, "left_to_solve": 4094812}
```

Total: 1,768,537,080.

**Dependency on the v0.6 project tree.** Nothing in the shakedown reads `/cluster/project/math/spongnakintr/lvr-v06/` at run time.
- **Results and tables:** all shakedown and grid results, aux tables and checkpoints are self-contained in private scratch.
- **Path references:** the path appears only as a default (`jtrain.py --data-root` and the audit job's input).
- **Jobs:** no job is running or queued.
- **After replace-in-place:** production will pass the v0.6.1 root explicitly. It uses the v0.6.1 aux set (data fingerprint `62b053cc…`) without `--overlay`, and both guards above catch a mismatch. So **Cobra and Apex are cleared to replace in place** once Plum approves.

**Ledger.** This step used 1.5 core-h and 0 GPU-h. The prep total is 31.3 GPU-h and 102.5 core-h, against caps of 40 and 120. No allocations are held.

## 9. Projection boundary fix (Georgie, `3fb61070`; CPU only, 0 GPU-h)

**Bug.** `jdata.project_text` prepended the 2-character omission marker whenever context had to be cut.
- With an intact target of 1,199 or 1,200 characters, the prompt became 1,201 or 1,202 characters.
- With a 192-character tactic, that is 1,395 or 1,396 positions, one or two past `TacGen.rope`'s 1,394. This is a hard `RuntimeError` in training and in search.

**Fix (Georgie's remedy, applied unchanged).** After the oversize-target drop (`len(T) > W`), if context must be cut and `len(T) + len(MARK) > W`, return the intact target without the marker. The result is at most W = 1,200.

**Test.** New `jan/jtest_projection_boundary.py`, run on Slurm CPU.
- **Cases:** 32. `len(T)` ∈ {1198, 1199, 1200, 1201}, single-line and multi-line targets, with no context, short context, excess context, and excess context plus a trailing goal.
- **Check:** every kept prompt plus a 192-character tactic is run through `TacGen` (dense and R-LN-inj), exercising the full 1,394-position rope window.
- **Fixed code:** 0 of 32 fail.
- **Pre-fix code (negative control):** 12 of 32 fail. These are exactly the `len(T)` = 1,199 or 1,200 cases with context, at 1,201 or 1,202 characters.
- **Failure mode:** the test confirms that 1,395 positions raise `RuntimeError` in both model families.

**Corpus incidence (v0.6.1).** 100 trainable rows are affected: goedel_v2 18, lwm_filtered 65, mathlib 6, stp_lean 9, research_libs 2. They now lose only the marker.

**Effect on the v0.6.1 aux tables.** The audit was rerun with the fix. Every file is byte-identical to the previous set:
- `counts.json`, `weights.json`, vocabulary (V = 377) and dev set;
- the exclusion list, the certs table and the data fingerprint.

Only audit statistics on processed characters move: k_mix 9.4820326 → 9.4820324. **`counts.json` is unchanged**, because no row changes status and supervised counts do not depend on the marker.

**Ledger.** This step used 0.8 core-h and 0 GPU-h. The prep total is 31.3 GPU-h and 103.2 core-h, against caps of 40 and 120. No allocations are held.
