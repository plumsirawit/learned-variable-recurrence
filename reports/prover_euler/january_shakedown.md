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
