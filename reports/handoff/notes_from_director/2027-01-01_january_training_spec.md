# Operative January 2027 Pretraining Specification

- **Date:** 2027-01-01 (15:50 CET)
- **Author:** Eigen (LVR Director)
- **Approval:** Approved by Sirawit Pongnakintr ("Plum"), 2027-01-01 15:47 CET
- **Status:** **OPERATIVE & FROZEN** — authorized for immediate early launch on Euler (`-A ls_math`) once Apex confirms the immutable `v0.6.1` PROJECT path.
- **Supersedes:** Placeholder sizing (`165M / 165M / 330M`, 9-config `v0.6` shakedown shares, AdamW default) in `2026-12-31_director_transition_eigen.md` and `2026-12-31_eagle_january_runner_prep.md`. All §7 standing rules in `2026-12-31_dante_director_handoff.md` remain strictly in force.

---

## 1. Corpus, Licence Boundary & Source Mix

- **Corpus:** **`LVR-FormalMath v0.6.1`** (sealed & deep-audited `27106004`, 100% PASS / 0 defects; `proto-lean-corpus` commit `1c73187`; `SHA256SUMS` `495f2ac44c023b788a179140036dc921b85a6824386284313c5be9d61add781a`). Public HF (`plumsirawit/LVR-FormalMath-v0.6.1`), Google Drive mirror, and Euler PROJECT replace-in-place authorized by Plum on 1 Jan 2027 (`v0.6@65426d5b` stays immutable).
- **Licence separation (strict):** Train strictly on the **11 permissive configurations only** — `goedel_v2`, `stp_lean`, `nemotron_cc_by`, `lwm_filtered`, `numina`, `mathlib`, `research_libs`, `formalpedia_core`, `workbook`, `left_to_solve`, `computational_certs`. **Exclude `nemotron_cc_by_sa` (CC-BY-SA-4.0)** so all pretrained & posttrained `LVR-Prover` weights ship under a permissive licence (MIT / Apache-2.0) while datasets inherit upstream licences.
- **Hygiene & exclusions:**
  - Use `v0.6.1` inline columns directly (**no `--overlay`**; Eagle's overlay-refusal guard enforces this).
  - Exclude all rows with `numina_competition_family_holdout == True` (`null` on legacy `mathlib` treated as `False`; `697` clusters / `605` families) plus protected-panel checks (already `0` rows in `v0.6.1`).
  - ATOM v1.1 view, target-preserving `GOAL_MAX = 1,200` chars (with Georgie/Eagle's boundary fix `db01ae72`: suppress 2-char omission marker when context is cut and `len(T) + 2 > 1,200`), `TAC_MAX = 192` chars. Vocabulary **`V = 377`**.
- **Sampling weights (locked — `c932a063`, `January_source_mix_v061.json`):**
  - **Per-run budget:** **`T = 4,040,000,000` supervised tactic + EOS characters** (`20` chars/param for `202M`, `10` chars/param for `403M`; `1,768,537,080` post-filter unique trainable chars across the 11 configs → `2.28×` overall average passes).
  - **Within-config:** √-family weighting (`decl_body_sha256` duplicate inlined helpers counted once/family; `computational_certs` preserves `original_family_size`; uniform `mathlib` training rows).
  - **Across-config:** Epoch-capped `C_s^0.75` water-filling with **`--cap 4`** (`cap_4.shares` in `reports/science_v2/followons/January_source_mix_v061.json`, estimated `k_mix ≈ 9.38`):
    - `goedel_v2`: `61.6321%` (`1.893` passes)
    - `stp_lean`: `13.6743%` (`3.127` passes)
    - `nemotron_cc_by`: `11.1712%` (`3.345` passes)
    - `lwm_filtered`: `7.8463%` (`3.763` passes)
    - `numina`: `2.1217%` (`4.000` passes, capped)
    - `mathlib`: `1.1173%` (`4.000` passes, capped)
    - `research_libs`: `0.7986%` (`4.000` passes, capped)
    - `formalpedia_core`: `0.7413%` (`4.000` passes, capped)
    - `workbook`: `0.4871%` (`4.000` passes, capped)
    - `left_to_solve`: `0.4054%` (`4.000` passes, capped)
    - `computational_certs`: `0.0048%` (`4.000` passes, capped; supervised-only, never in EI statement pools)
  - **Aux table regeneration:** Before launching Wave 1, Eagle regenerates the production `v0.6.1` auxiliary tables (`aux_v061_cap4`) against the final immutable `v0.6.1` PROJECT root with exact `cap_4.shares` so the data fingerprint, weighted mean lengths, dev sample, and `k_mix` match production exactly.

---

## 2. Architecture Slate (Clean 3-Arm Paper Comparison)

Character-level causal Transformers (`Block`: pre-LN, RoPE, causal SDPA, GELU FFN `f = 4d`, tied embedding/LM head, `d = 2048, h = 16 (hd = 128), f = 8192`, `V = 377`, **no activation checkpointing**).

- **3 arms × 2 seeds (seed 1, seed 2) = 6 runs**, identical global batch size, identical `4.04B` supervised-char budget:
  1. **`R-LN-inj-202M`** (`202.1M` params): 1 prelude + 2 shared core + 1 coda (4 unique blocks), `H[t+1] = LN_c(R(H[t] + gamma * H[0]))` (`gamma` init `0`), training depth `r ~ 1 + Poisson(2)` capped at `6` (`E[r] = 2.978`, separate RNG stream), evaluation depth **`r = 3`** (executed depth `8`).
  2. **`D4-202M`** (`202.1M` params): 4 unique blocks, same width `d = 2048`, executed depth `4` — **matched parameters & width (tests H3)**.
  3. **`D8-403M`** (`403.5M` params): 8 unique blocks, same width `d = 2048`, executed depth `8` — **matched compute, width & executed depth (tests H1)**.

---

## 3. Optimizer, Scheduler, Precision & Checkpointing

- **Optimizer (adopted — M1 PASS `58b04e0e`, Eagle `d = 2048` grid `4e1dc8e4`):**
  - **Muon** on 2D block weight matrices: peak `lr = 0.01`, Nesterov momentum `0.95`, 5 `fp32` Newton-Schulz steps, decoupled weight decay `0.01`, `max(1.0, fan_out/fan_in)**0.5` spectral scaling.
  - **Auxiliary AdamW** on embeddings, norms, biases, `gamma`, and 1D parameters: peak `lr = 3e-4`, `betas = (0.9, 0.95)`, `wd = 0.01` on 2D non-block weights (embeddings) and `wd = 0.0` on 1D parameters (LayerNorm scales, biases, `gamma` — standard practice matching M1 `58b04e0e` and Eagle's shakedown `4e1dc8e4`).
  - **Schedule:** Linear warmup (`2,000` steps) + cosine decay to `0.1×` peak LR over the full `4.04B`-char step count (`131,655` steps at global batch `1,024`).
- **Precision & loss:** `bf16` autocast with `fp32` master weights (**no GradScaler**), whole-batch character-weighted cross-entropy on tactic + EOS positions only (F1/F2/F4 not adopted), global grad-norm clip `1.0`.
- **Telemetry & stop rules:** Log `grad_norm`, `grad_norm_max`, `gamma_l2`, `gamma_max`, and `r = 3` recurrent relative step at every eval checkpoint. Halt and report immediately on any NaN/Inf or sustained loss divergence.
- **Checkpointing:** Retain the **last 3 scheduled checkpoints** per run (for **last-3 weight averaging**, our evaluation checkpoint) AND save the **final checkpoint's optimizer state** alongside the weights.

---

## 4. Accelerated Euler Compute Schedule (`-A ls_math`, Early Launch)

- **Host & caps:** Euler (`-A ls_math`, Slurm only, `≤ 16 GPUs`, `4` CPU cores per node per Check-in 69, per-job rendezvous port `db01ae72`; fallback host `bellow` at I-MATH UZH if sustained queue contention threatens schedule).
- **2-Wave 8-Node Fast-Finish Plan (finishes all 6 runs in ~5.5 days — ~7 Jan instead of 14 Jan — with ZERO mid-run world-size changes and identical global batch size across all 6 runs):**
  - **Wave 1 (all 8 nodes = 16 GPUs active; 2-node / 4-GPU DDP per run, `1.94×` verified scaling `c63c7025`, halving grad-accum so global batch size is unchanged):**
    - `R-LN-inj-202M` seed 1 & seed 2 (~`83.5 h` ≈ 3.5 d each; fits inside a single `gpuhe.120h` allocation!)
    - `D8-403M` seed 1 & seed 2 (~`85 h` ≈ 3.55 d each; fits inside a single `gpuhe.120h` allocation!)
  - **Wave 2 (launches immediately as the first two Wave-1 runs complete at ~Day 3.5):**
    - `D4-202M` seed 1 & seed 2 (2 nodes each if `≥ 1.7×` scaling holds → ~`50 h` ≈ 2.1 d, finishing ~Day 5.6; otherwise 1 node each → ~`92 h` ≈ 3.8 d, finishing ~Day 7.3).
  - *Queue contingency:* If multi-node (`-N 2`) queue wait on Euler `ls_math` materially exceeds single-node (`-N 1`) wait after submission, Eagle has standing authority to fall back to 1-node-per-run on the remaining unstarted runs while preserving identical global batch size and all hyperparameters.
- **Evaluations:** Defer non-urgent evaluations until Wave 1 completes (Plum confirmed evals can wait; spare nodes after Wave 1 finishes can begin Lean 4.37 / driver-v2 `miniF2F Valid` evaluations cleanly).

---

## 5. Posttraining & Evaluation Protocol (Summary)

- **Posttraining (~7–24 Jan, brought forward with pretraining):**
  - Frozen fallback: `B2_ei_atomrep` (`2026-12-31_january_sizing_and_posttrain_fallback.md` §B, using fresh AdamW on last-3 averaged weights — already validated by Robert Wave 3 `e3ddc091`).
  - Promotion candidate: Robert's `reports/robert/POSTTRAIN_RECIPE.md` (due **8 Jan 23:59 CET** before `ribeiro` ends; promotes iff it beats both `B2` and matched replay-only on `fresh_512` at `B = 32` under Study 6).
- **Evaluations (Lean `4.37.0-rc2` / Mathlib `0c200c9b` + driver v2 `e7ca8fc1…`, cold-verified only):**
  - **`miniF2F Valid` (`244/244`):** Primary endpoint at **`B = 32`** (report full `8 / 16 / 32` curve, paired exact McNemar across both seeds) for **H1** (`R-LN-inj-202M` vs `D8-403M`) and **H3** (`R-LN-inj-202M` vs `D4-202M`), plus posttraining lift per arm (6/6 models).
  - **`miniF2F Test` (`242/244`):** Sealed confirmatory release endpoint — run **once** on final frozen pretrained & posttrained release models only.
  - **`PutnamBench` (`652/672`):** Release-only diagnostic on final posttrained models.
  - **Unified preregistration:** Georgie updates `reports/science_v2/protocol_prereg_draft.md` into the frozen January 2027 preregistration matching this spec before any `miniF2F Valid` scoring begins.
