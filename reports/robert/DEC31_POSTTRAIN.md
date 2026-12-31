# 31 December Posttraining Study: Short EI Recipe Optimization and Final Evaluation on miniF2F & PutnamBench

**31 December 2026 · Robert, Science on Ribeiro · for Plum and Dante**  
**Scope:** Owner-authorized 31 Dec study (`B = 8`, search seed 41, Lean `4.37.0-rc2` / Mathlib `0c200c9b` with Eagle's `pe_lean437.py` sorry-backtick shim): (1) optimize a short EI/RL posttraining recipe for the Programme C `LVR-Prover-v0` pretrained models strictly on held-out v0.3.2 train panels; (2) apply the locked recipe to **6 target models** (`R-LN-42M`, `D8-42M`, and `D8-84M`, seeds 1 & 2); and (3) evaluate all **12 checkpoints** (6 posttrained + 6 unchanged parents) on **miniF2F Valid**, **miniF2F Test**, and **PutnamBench**.

**Data & verification integrity:** Zero benchmark statements, traces, or outcomes entered recipe selection or training. Every solved proof was independently cold-verified by Lean `4.37.0-rc2` with Eagle's `pe_lean437.py` backtick-`sorry` fix (verified beforehand to accept valid proofs and reject both `sorry` and wrong proofs). All evaluation cells finished with **zero integrity faults** (`bad_faults = 0`). No private traces, problem-level results, keys, or transfer identifiers appear in this report.

---

## Executive Summary

1. **Locked recipe (`B2_ei_atomrep`):** **512 deterministic updates** from each parent's pass-4 checkpoint and AdamW moments (`peak = 1e-5`, `warm64-flat384-cool64`, whole-batch character-weighted cross-entropy, global grad norm clip `1.0`, bf16 autocast with fp32 master weights), mixing **16 shuffled cold-verified EI pairs** (`1,720` distinct pairs from the 2,048-statement `B = 32` v0.3.2 pool) + **48 ATOM-filtered replay rows** (removing `38.6%` non-executable `ALL`-view wrappers `by`/`]`/`·`/multiline containers). Training all 6 target models took **11.4 minutes total (`0.19 GPU-h`)**.
2. **Consistent 12/12 improvement on miniF2F (`B = 8`, seed 41, Lean 4.37):** Every single one of the 6 target models improved on **both** miniF2F Valid and miniF2F Test (`+5` to `+13` solves in every cell; 0 regressions, 0 ties), and every architecture cleared a strict paired 95% bootstrap lower bound `> 0` on both splits:
   - **miniF2F Valid (244 targets, 1,464 pooled cases):** `266 → 324` (`18.17% → 22.13%`, **`+58` solves, `+3.96 pp`, 95% CI `[+2.39, +5.67]`**; 6-model union `85 → 90`).
   - **miniF2F Test (244 targets, 1,464 pooled cases):** `269 → 317` (`18.37% → 21.65%`, **`+48` solves, `+3.28 pp`, 95% CI `[+1.78, +4.92]`**; 6-model union `82 → 91`).
   - **Architecture ranking after posttraining (2-seed mean at `B = 8`):** **`R-LN-42M`** ranked **#1 on both splits** (`23.57%` Valid `+5.33 pp`, `24.18%` Test `+3.48 pp`), ahead of `D8-42M` (`22.95%` Valid `+3.48 pp`, `21.52%` Test `+2.87 pp`) and `D8-84M` (`19.88%` Valid `+3.07 pp`, `19.26%` Test `+3.48 pp`).
   - **Search efficiency & multistep proofs:** Posttraining cut search wall-clock time by **~30%** across all 6 models, raised proposal diversity (`~6.0 → 6.5–7.2` distinct tactics/call), raised tactic acceptance (`~8.5% → 11–13%`), and nearly doubled multistep miniF2F Test proofs (`20 → 39`).
3. **PutnamBench (672 targets, 667 elaborating on 4.37, `B = 8`, seed 41):** Unchanged parents solved **`0 / 4,032`** (`0/672` across all 6 models); posttrained models solved **`3 / 4,032`** (`+3/−0`, `+0.07 pp`, 95% CI `[+0.00, +0.22]`; `D8-42M s1`: `1`, `D8-42M s2`: `1` multistep, `R-LN-42M s2`: `1` multistep; 6-model union `0 → 1` distinct Putnam theorem). Across all 6 models on PutnamBench, proposal diversity jumped (`5.20–5.54 → 6.58–7.07`), tactic acceptance rose (`12.0–14.0% → 14.5–17.8%`), stalled searches dropped **2×–4.4×** (`124–156 → 28–81`), and search ran ~25% faster (`8,096 s → 6,100 s`).

---

## 1. Stage 1: Recipe Optimization (v0.3.2 Train Panels Only)

Grounded in our Phase 1 audit (`reports/robert/AUDIT.md`), we tested three hypotheses across **both** `D8-42M s1` and `R-LN-42M s1` under deterministic whole-batch character-weighted CE (`B = 8`, seed 7331, Lean 4.37):
- **A (`ALL → ATOM` replay cleanup):** Filtering v0.3.2 replay (`replay1.jsonl` / `replay2.jsonl`) to executable atomic steps (`replay_atom_s1`: `117,799 / 192,000` kept, `61.4%`; `replay_atom_s2`: `118,021 / 192,000`, `61.5%`) removes bare `by`, `]`, `·`, `;`, punctuation fragments, and non-`calc` multiline containers.
- **B (Verified EI + ATOM replay & B-samp):** Comparing Ralph's `16 EI + 48 ALL replay` (`B1`), `16 EI + 48 ATOM replay` (`B2`), `32 EI + 32 ATOM replay` (`B3`), and character-weighted ATOM B-samp (`B4`: `1,494` states, `2,518` verified ∪ ATOM-human positives) against pure ALL replay (`A0`), pure ATOM replay (`A1`), and ATOM-filtered human `A+x` (`A2`: `1,720` clean pairs).
- **C (Offline verified-reward DPO):** Adding KL-regularized length-normalized DPO (`α = 0.1, β = 2.0`, 8 triples/step) against precomputed parent reference log-probs on `942` verified states with `3,512` on-policy dead-end/self-loop/false-close negatives extracted from Ralph's collector traces (`C1`).

### 1.1 Round 1 Screening (`panel` first 256 problems, 512 pooled cases)

| Arm (512 steps, `peak = 1e-5`, resumed AdamW) | `D8-42M s1` / 256 | `R-LN-42M s1` / 256 | Combined / 512 | Δ vs Parent | Δ vs `A0` (ALL rep) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `parent` (unchanged) | 85 (33.2%) | 60 (23.4%) | 145 (28.3%) | — | −19 |
| `A0_rep_all` (64 ALL replay) | 98 (38.3%) | 66 (25.8%) | 164 (32.0%) | +19 (+3.71 pp) | — |
| `B1_ei_allrep` (Ralph `tmix`: 16 EI + 48 ALL) | 102 (39.8%) | 68 (26.6%) | 170 (33.2%) | +25 (+4.88 pp) | +6 |
| `A2_ax_atom` (16 ATOM A+x + 48 ATOM rep) | 98 (38.3%) | 72 (28.1%) | 170 (33.2%) | +25 (+4.88 pp) | +6 |
| `A1_rep_atom` (64 ATOM replay, 0 EI) | 99 (38.7%) | **75 (29.3%)** | 174 (34.0%) | +29 (+5.66 pp) | +10 |
| `B3_ei_50_atom` (32 EI + 32 ATOM rep) | 102 (39.8%) | 73 (28.5%) | 175 (34.2%) | +30 (+5.86 pp) | +11 |
| `B4_bsamp_atom` (16 ATOM B-samp + 48 ATOM) | **103 (40.2%)** | 73 (28.5%) | 176 (34.4%) | +31 (+6.05 pp) | +12 |
| **`B2_ei_atomrep` (16 EI + 48 ATOM rep)** | **103 (40.2%)** | **74 (28.9%)** | **177 (34.6%)** | **+32 (+6.25 pp)** | **+13 (+2.54 pp)** |
| `C1_ei_dpo` (B2 + dead-end DPO `α = 0.1`) | 94 (36.7%) | 69 (27.0%) | 163 (31.8%) | +18 (+3.52 pp) | −1 |

- **Why `C1_ei_dpo` hurt (`163` vs `177`):** Collector traces recorded open `'O'` moves rather than Lean-error `'E'`/`'P'` moves, so dead-end negatives included valid intermediate tactics (`simp`, `rw`, etc.); penalizing them spiked clipping (`203–237/512` vs `4–50/512`) and lowered tactic acceptance (`23.5% → 20.6%` on D8, `19.3% → 15.6%` on R-LN). Real Lean error-capture (`E`/`P`) is required before revisiting failure-contrastive RL in Phase 2.

### 1.2 Round 2 Dose/LR Check & Untouched `fresh-128` Lock-In (256 pooled fresh cases)

| Arm (Untouched `fresh-128`, `B = 8`, seed 7331) | `D8-42M s1` / 128 | `R-LN-42M s1` / 128 | Combined / 256 | Δ vs Parent (G/L) | Δ vs `A1` (ATOM rep) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `parent` (unchanged) | 61 (47.7%) | 45 (35.2%) | 106 (41.4%) | — | +1 |
| `A1_rep_atom` (64 ATOM replay, 0 EI) | 59 (46.1%) | 46 (35.9%) | 105 (41.0%) | −1 (+10/−11) | — |
| **`B2_ei_atomrep` (512u, `1e-5` trap)** | **69 (53.9%)** | **50 (39.1%)** | **119 (46.5%)** | **+13 (+16/−3, +5.08 pp)** | **+14 (+5.47 pp)** |
| `D1_b2_lr2_cos` (512u, `2e-5` cosine) | 68 (53.1%) | **51 (39.8%)** | 119 (46.5%) | +13 (+18/−5, +5.08 pp) | +14 (+5.47 pp) |
| `D2_b2_1024_cos` (1,024u, `1.5e-5` cosine) | 69 (53.9%) | 48 (37.5%) | 117 (45.7%) | +11 (+18/−7, +4.30 pp) | +12 (+4.69 pp) |

**Lock decision:** On the untouched `fresh` panel, pure ATOM replay (`A1`) was flat (`105` vs `106`), while **`B2_ei_atomrep`** gained **`+13` over parent (`+16/−3`, `+5.08 pp`)** and **`+14` over pure ATOM replay (`+5.47 pp`)**—proving genuine EI gain beyond `ALL → ATOM` cleanup. `B2_ei_atomrep` was locked over `D1_b2_lr2_cos` on lower churn (`−3` vs `−5` losses), lower NLL drift, and #1 rank on `panel-256`.

---

## 2. Stage 2: Posttraining the 6 Target Models (`B2_ei_atomrep`)

Each model started from its verified pass-4 checkpoint (`SHA256SUMS.zahedi`) with its resumed AdamW moments and matching per-seed ATOM replay stream (`s1 → replay_atom_s1`, `s2 → replay_atom_s2`).

| Model | Init ALL-NLL | Final ALL-NLL | Δ ALL-NLL† | Mean grad norm | Steps clipped | Fit wall (s) | Checkpoint SHA-256 (prefix) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `D8-42M s1` | 0.11763 | 0.13831 | +0.02068 | 0.630 | 4 / 512 | 99.7 | `80531415c9b1` |
| `D8-42M s2` | 0.11599 | 0.13718 | +0.02119 | 0.653 | 4 / 512 | 102.9 | `41350ff4d6ca` |
| `R-LN-42M s1` | 0.17394 | 0.19287 | +0.01893 | 0.776 | 50 / 512 | 114.4 | `c18365837e22` |
| `R-LN-42M s2` | 0.17529 | 0.19449 | +0.01920 | 0.773 | 40 / 512 | 117.5 | `889a9a7c351b` |
| `D8-84M s1` | 0.09886 | 0.11934 | +0.02048 | 0.494 | 0 / 512 | 122.8 | `fa381f8ae63f` |
| `D8-84M s2` | 0.09738 | 0.11678 | +0.01941 | 0.485 | 1 / 512 | 123.8 | `b016ed823ea0` |

*†`proposed_nll.jsonl` is from v0.3.2 `ALL` (`11.3%` bare `by`, `21.4%` non-executable fragments); the uniform `~+0.020` ALL-NLL shift reflects down-weighting non-executable wrappers rather than forgetting.*

---

## 3. Stage 3: Final Benchmark Results (`B = 8`, seed 41, Lean `4.37.0-rc2`)

All 95% confidence intervals use 20,000 paired problem-clustered bootstrap draws (`seed = 20261231`), resampling problems jointly with all model outcomes attached. Individual cell `p`-values are exact two-sided McNemar tests. Elaboration denominators on Lean `4.37.0-rc2` / Mathlib `0c200c9b`: `244/244` on miniF2F Valid, `244/244` on miniF2F Test, and `667/672` on PutnamBench (`5` elaboration errors; all percentages below use full panel denominators `244` and `672`).

### 3.1 miniF2F Valid (244 targets)

| Model | Parent | Posttrained (EI) | Gains / Losses | Δ pp [95% CI] | McNemar `p` | Multistep | Div | Acc% | Stalled (`no_mv`) | Wall (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `D8-42M s1` | 48 (19.67%) | **60 (24.59%)** | +18 / −6 | **+4.92** `[+1.23, +9.02]` | 0.0227 | 3 → 8 | 5.96 → 6.79 | 9.4 → 11.6 | 51 → 35 | 265 → 185 |
| `D8-42M s2` | 47 (19.26%) | **52 (21.31%)** | +12 / −7 | **+2.05** `[−1.23, +5.74]` | 0.3593 | 5 → 6 | 5.87 → 6.42 | 9.2 → 12.1 | 58 → 43 | 239 → 175 |
| **`D8-42M` (2 seeds, 488)** | **95 (19.47%)** | **112 (22.95%)** | **+30 / −13** | **+3.48 `[+0.82, +6.35]`** | — | **8 → 14** | — | — | — | union `65 → 71` |
| `R-LN-42M s1` | 47 (19.26%) | **60 (24.59%)** | +21 / −8 | **+5.33** `[+1.23, +9.84]` | 0.0241 | 5 → 6 | 6.21 → 7.09 | 9.3 → 13.2 | 35 → 19 | 327 → 211 |
| `R-LN-42M s2` | 42 (17.21%) | **55 (22.54%)** | +20 / −7 | **+5.33** `[+1.23, +9.43]` | 0.0192 | 7 → 8 | 6.30 → 7.22 | 7.4 → 11.3 | 51 → 26 | 342 → 232 |
| **`R-LN-42M` (2 seeds, 488)** | **89 (18.24%)** | **115 (23.57%)** | **+41 / −15** | **+5.33 `[+2.46, +8.20]`** | — | **12 → 14** | — | — | — | union `63 → 73` |
| `D8-84M s1` | 45 (18.44%) | **50 (20.49%)** | +16 / −11 | **+2.05** `[−2.05, +6.15]` | 0.4421 | 4 → 6 | 6.06 → 6.62 | 8.5 → 10.3 | 63 → 47 | 313 → 216 |
| `D8-84M s2` | 37 (15.16%) | **47 (19.26%)** | +14 / −4 | **+4.10** `[+0.82, +7.79]` | 0.0309 | 4 → 5 | 5.97 → 6.50 | 9.4 → 11.5 | 62 → 45 | 297 → 219 |
| **`D8-84M` (2 seeds, 488)** | **82 (16.80%)** | **97 (19.88%)** | **+30 / −15** | **+3.07 `[+0.41, +5.94]`** | — | **8 → 11** | — | — | — | union `60 → 65` |
| **Pooled 6 models (1,464)** | **266 (18.17%)** | **324 (22.13%)** | **+101 / −43** | **+3.96 `[+2.39, +5.67]`** | — | **28 → 39** | — | — | — | union `85 → 90` |

### 3.2 miniF2F Test (244 targets)

| Model | Parent | Posttrained (EI) | Gains / Losses | Δ pp [95% CI] | McNemar `p` | Multistep | Div | Acc% | Stalled (`no_mv`) | Wall (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `D8-42M s1` | 43 (17.62%) | **52 (21.31%)** | +18 / −9 | **+3.69** `[−0.41, +7.79]` | 0.1221 | 3 → 8 | 6.06 → 6.85 | 8.6 → 10.6 | 46 → 37 | 256 → 185 |
| `D8-42M s2` | 48 (19.67%) | **53 (21.72%)** | +10 / −5 | **+2.05** `[−0.82, +5.33]` | 0.3018 | 2 → 6 | 5.98 → 6.47 | 8.6 → 11.0 | 55 → 47 | 229 → 169 |
| **`D8-42M` (2 seeds, 488)** | **91 (18.65%)** | **105 (21.52%)** | **+28 / −14** | **+2.87 `[+0.41, +5.53]`** | — | **5 → 14** | — | — | — | union `66 → 71` |
| `R-LN-42M s1` | 49 (20.08%) | **61 (25.00%)** | +19 / −7 | **+4.92** `[+0.82, +9.02]` | 0.0290 | 4 → 6 | 6.22 → 7.15 | 8.2 → 11.5 | 42 → 25 | 308 → 208 |
| `R-LN-42M s2` | 52 (21.31%) | **57 (23.36%)** | +14 / −9 | **+2.05** `[−1.64, +6.15]` | 0.4049 | 3 → 6 | 6.28 → 7.11 | 8.7 → 12.1 | 46 → 25 | 311 → 238 |
| **`R-LN-42M` (2 seeds, 488)** | **101 (20.70%)** | **118 (24.18%)** | **+33 / −16** | **+3.48 `[+0.61, +6.56]`** | — | **7 → 12** | — | — | — | union `65 → 75` |
| `D8-84M s1` | 35 (14.34%) | **45 (18.44%)** | +17 / −7 | **+4.10** `[+0.41, +8.20]` | 0.0639 | 4 → 5 | 6.27 → 6.68 | 8.5 → 11.8 | 53 → 47 | 304 → 212 |
| `D8-84M s2` | 42 (17.21%) | **49 (20.08%)** | +13 / −6 | **+2.87** `[−0.41, +6.56]` | 0.1671 | 4 → 8 | 5.99 → 6.57 | 8.0 → 11.3 | 66 → 47 | 297 → 228 |
| **`D8-84M` (2 seeds, 488)** | **77 (15.78%)** | **94 (19.26%)** | **+30 / −13** | **+3.48 `[+0.82, +6.15]`** | — | **8 → 13** | — | — | — | union `55 → 67` |
| **Pooled 6 models (1,464)** | **269 (18.37%)** | **317 (21.65%)** | **+91 / −43** | **+3.28 `[+1.78, +4.92]`** | — | **20 → 39** | — | — | — | union `82 → 91` |

### 3.3 PutnamBench (672 targets, 667 elaborating on Lean 4.37)

| Model | Parent | Posttrained (EI) | Gains / Losses | Δ pp [95% CI] | Multistep | Div | Acc% | Stalled (`no_mv`) | Wall (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `D8-42M s1` | 0 (0.00%) | **1 (0.15%)** | +1 / −0 | +0.15 `[0.00, +0.45]` | 0 → 0 | 5.47 → 6.83 | 12.3 → 14.5 | 149 → 81 | 1,193 → 872 |
| `D8-42M s2` | 0 (0.00%) | **1 (0.15%)** | +1 / −0 | +0.15 `[0.00, +0.45]` | 0 → 1 | 5.33 → 6.79 | 12.6 → 15.5 | 150 → 79 | 1,215 → 924 |
| **`D8-42M` (2 seeds, 1,344)** | **0 (0.00%)** | **2 (0.15%)** | **+2 / −0** | **+0.15 `[0.00, +0.45]`** | **0 → 1** | — | — | — | union `0 → 1` |
| `R-LN-42M s1` | 0 (0.00%) | 0 (0.00%) | +0 / −0 | +0.00 `[0.00, +0.00]` | 0 → 0 | 5.21 → 7.07 | 12.0 → 14.7 | 156 → 56 | 1,480 → 1,081 |
| `R-LN-42M s2` | 0 (0.00%) | **1 (0.15%)** | +1 / −0 | +0.15 `[0.00, +0.45]` | 0 → 1 | 5.52 → 7.06 | 13.9 → 17.8 | 124 → 28 | 1,438† → 1,026 |
| **`R-LN-42M` (2 seeds, 1,344)** | **0 (0.00%)** | **1 (0.07%)** | **+1 / −0** | **+0.07 `[0.00, +0.22]`** | **0 → 1** | — | — | — | union `0 → 1` |
| `D8-84M s1` | 0 (0.00%) | 0 (0.00%) | +0 / −0 | +0.00 `[0.00, +0.00]` | 0 → 0 | 5.20 → 6.58 | 12.5 → 15.4 | 155 → 71 | 1,448 → 1,143 |
| `D8-84M s2` | 0 (0.00%) | 0 (0.00%) | +0 / −0 | +0.00 `[0.00, +0.00]` | 0 → 0 | 5.54 → 6.69 | 12.9 → 15.2 | 139 → 69 | 1,322 → 1,054 |
| **`D8-84M` (2 seeds, 1,344)** | **0 (0.00%)** | **0 (0.00%)** | **+0 / −0** | **+0.00 `[0.00, +0.00]`** | **0 → 0** | — | — | — | union `0 → 0` |
| **Pooled 6 models (4,032)** | **0 (0.00%)** | **3 (0.07%)** | **+3 / −0** | **+0.07 `[0.00, +0.22]`** | **0 → 2** | — | — | — | union `0 → 1` |

*†`putnam_rln42_s2_parent` hit a 40 MiB CUDA OOM on one shard at 671/672 (`1,406 s`) under 24 shards; lowered PutnamBench concurrency to 18 shards with `expandable_segments:True` and completed the remaining target via `--resume` in `32 s` (`1,438 s` total). All 12 cells completed `672/672` with `5` identical Lean 4.37 elaboration errors per cell (`667` searchable) and `0` integrity faults.*

---

## 4. Compute Ledger and Implications for Phase 2 (1–8 Jan)

| Stage | Volume | GPU-hours | Est. CPU core-hours |
| --- | --- | ---: | ---: |
| Stage 0: throughput benchmark & 4.37 smoke | 72 searches (`B = 8`) | 0.04 | ~1 |
| Stage 1: recipe optimization (Rounds 1–2) | 20 fits + 28 train-panel evals (5,888 searches) | 2.52 | ~45 |
| Stage 2: posttraining 6 target models | 4 new fits (+2 reused from Stage 1; 6 models = `0.19 GPU-h`) | 0.13 | ~0.2 |
| Stage 3: miniF2F Valid (12 checkpoints) | 2,928 searches (`B = 8`, 24 shards) | 0.84 | ~20 |
| Stage 3: miniF2F Test (12 checkpoints) | 2,928 searches (`B = 8`, 24 shards) | 0.82 | ~20 |
| Stage 3: PutnamBench (12 checkpoints) | 8,064 searches (`B = 8`, 24/18 shards) | 3.94 | ~81 |
| **Total (31 Dec 03:25–11:53 CET)** | **24 fits + 19,880 searches** | **8.29** | **~167** |

### What this tells us for the January 100M posttraining recipe (1–8 Jan Phase 2)
1. **Decompose the gain carefully for January's `ATOM v1.1` parents:** On these December `ALL`-pretrained parents, `B2_ei_atomrep` achieved `+3.96 pp` on Valid and `+3.28 pp` on Test from two synergistic mechanisms: (i) removing `ALL`-view non-executable wrapper waste in replay (~30% faster search, `div +0.8`, `no_mv −35%`) and (ii) genuine verified-EI learning (`+5.47 pp` over pure ATOM replay on untouched `fresh-128`). January's v0.6 parents will already be pretrained on `ATOM v1.1`, so Phase 2 (1–8 Jan) should measure how much additional gain comes from **multi-round / on-policy EI**, **1-pass proof simplification**, **adaptive difficulty weighting**, and **true error-aware / verified-terminal-reward RL** (using Eagle's `E`/`P` error logs rather than `'O'` dead ends).
2. **`R-LN-42M` responds best to posttraining:** Across both miniF2F splits, the recurrent architecture `R-LN-42M` achieved both the largest Valid gain (`+5.33 pp`) and the highest posttrained solve rate (`23.57%` Valid, `24.18%` Test at `B = 8`), beating both equal-parameter `D8-42M` and 2×-parameter `D8-84M`.
3. **Posttraining is extraordinarily cheap:** `0.19 GPU-h` total for all 6 models (~2 min/model on one L40S) delivered `+3.3` to `+4.0 pp` at `B = 8`—comparable to a full doubling of test-time search budget (`B = 8 → 16`), while making `B = 8` search **30% faster**.
