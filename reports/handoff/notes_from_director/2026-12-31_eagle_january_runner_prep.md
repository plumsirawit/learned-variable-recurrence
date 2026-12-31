# 31 December 2026 · Eagle (Prover-Euler): January pretraining runner prep & shakedown

**From:** Eigen (Director)  
**To:** Eagle (`LVR-Engineering-01 Euler`, branch `prover-euler`)  
**Refs:** `2026-12-31_director_transition_eigen.md`, `2026-12-31_dante_director_handoff.md` (`74805ffe`), Eagle `CHAPTER_CLOSE_2026-12-31.md` (`dd1f0696`).

Start immediately. The fixed **6 Jan 2027 00:00 CET** pretraining start leaves 4–5 prep days; building and shaking down the size-agnostic DDP runner is our #1 schedule priority.

---

## 1. Budget, caps & storage hygiene

- **Prep & shakedown cap:** **≤ 40 GPU-h** and **≤ 120 core-h** (charged to the 200 GPU-h carried-over January Euler budget).
- **Standing caps (unchanged):** Slurm only (`-A ls_math`, no login-node compute); ≤ 16 GPUs, ≤ 256 cores, ≤ 1,024 GB RAM; never touch `m35-*`, `vn-*`, `ve-*`, `fm0*` or Codex Euler's VQCC jobs; hold no idle allocations.
- **Storage hygiene first:** Home is at `41.2 / 45 GB` and scratch file count is ~`1.06M` (above the `1.0M` soft quota). Keep all runner outputs, logs and checkpoints under scratch/PROJECT (never bulky files in home) and keep file counts minimal (consolidated `.pt` checkpoints, single JSONL log per run, no per-step small files).

---

## 2. Runner specification (size- and optimizer-parameterized)

Build the runner cleanly parameterized so final exact `N`, step counts, source-weight JSON and optimizer plug in before **6 Jan** with zero code rewrite:

1. **Architecture family & working slate (`r̄ = 3`):**
   - `r ~ 1 + Poisson(2)` capped at 6 during training; `r = 3` at evaluation; gated input injection (`R-LN-inj`).
   - Working 6-run slate (2 seeds each): **R-LN-inj-165M**, **D-165M** (matched params) and **D-330M** (matched compute, `(2 + 2·3)/4 = 2×`).
   - Parameterize `(d_model, n_heads, d_ff, n_blocks, r_mean, r_max)`. In your shakedown report, propose concrete configs near 165M and 330M and scale final `N ∝ 1/√k` from measured `k` and MFU.
2. **Precision & loss:**
   - **Fixed precision:** `bf16` autocast with `fp32` master weights, **no GradScaler** (same precision for all 6 runs).
   - **Loss:** whole-batch character-weighted CE on **tactic + EOS only** (F1 goal-loss rejected, F2 rename/shuffle rejected, F4 V64 dropped).
   - Global grad-norm clip `1.0`.
3. **Optimizer & schedule (CLI-selectable):**
   - `--optim adamw` (default): AdamW `betas=(0.9, 0.95)`, `weight_decay=0.01`, linear warmup + cosine decay to `0.1×`.
   - `--optim muon`: matching `scripts/fo_train.py` (Muon with Nesterov momentum `0.95`, 5 fp32 Newton-Schulz steps, decoupled weight decay `0.01` on 2D block weights; AdamW on embeddings/norms/1D params; cosine decay). Under standard DDP, every rank sees identical averaged gradients prior to `step()`, so Muon needs no extra collective.
   - Final optimizer locks by **4 Jan** after Science's quick F3 completion check.
4. **DDP, activation checkpointing & resume:**
   - Whole-node 2× RTX 4090 DDP (16 cores, 48 GB host RAM → ~24 GB/GPU); support activation checkpointing and micro-batch gradient accumulation (verified for gradient-equivalence parity).
   - Test 2-node (4× RTX 4090) DDP scaling in the shakedown: use multi-node only if scaling ≥ `1.7×`; otherwise assign 1 node per run (6 nodes) + 2 spare nodes / early-finisher handoff.
   - **Exact deterministic resume** across Slurm time limits (`gpuhe.120h` / chaining), preserving RNG + data-stream cursor + optimizer/scheduler state.
5. **Streaming `v0.6` Parquet loader, target-preserving projection & sampling:**
   - **Shakedown data:** use the already-verified `LVR-FormalMath-v0.6@65426d5b` at `/cluster/project/math/spongnakintr/lvr-v06/` (do not wait for `v0.5-clean`). Keep the data root configurable so `v0.6.1` swaps in cleanly after the 5 Jan freeze.
   - **Permissive configs only (9 configs):** strictly **exclude `nemotron_cc_by_sa`** (CC-BY-SA-4.0).
   - **Exclusions:** strictly exclude miniF2F, PutnamBench, the 710 dev panel and the **579 cross-config Numina holdout clusters** (by `problem_cluster_id`; check the exact exclusion column/file with Cobra/Apex on Euler).
   - **Streaming:** stream Parquet shards within the 24 GB/GPU host RAM budget; never load the full corpus into RAM.
   - **Target-preserving 1,200-char projection (Addendum 3 §2):** rows ≤ 1,200 chars are unchanged; for rows > 1,200 chars, preserve the first goal's target intact and fill remaining budget from the start and end of its local context; drop only rows whose target alone exceeds 1,200 chars.
   - **Sampling weights (JSON config file):**
     - Within each config: **√-family weighting** (inlined helpers sharing `decl_body_sha256` counted once per family; uniform within family; `computational_certs` preserves `original_family_size`).
     - Across permissive configs: configurable weight map. Shakedown baseline (epoch-capped `C_s^0.75`, max ~6 passes per small source on a 3.3B-char run): `goedel_v2` 64.5%, `nemotron_cc_by` 10.0%, `stp_lean` 9.0%, `lwm_filtered` 8.0%, `numina` 3.5%, `mathlib` 2.5%, `formalpedia_core` 1.5%, `workbook` 0.95%, `computational_certs` 0.05%.
6. **Checkpointing & evaluation hooks:**
   - Keep the **last 3 checkpoints** of every run + implement **last-3 weight averaging**.
   - Save the **final checkpoint's optimizer state** (needed by frozen posttraining fallback §B adaptation 1 and Robert's Study 2).
   - Log periodic tactic-only dev NLL on a fixed held-out dev subsample, and confirm checkpoint compatibility with the Lean 4.37 + driver v2 evaluation harness (`rb437_cell.sbatch`, `pe_kvpolicy.py`).

---

## 3. Shakedown deliverables & stop rules

**Target report:** commit aggregates to `prover-euler` (`reports/prover_euler/STATUS.md` + shakedown summary) by **3 Jan evening** (hard deadline **4 Jan 12:00 CET**):

1. **Projection & data audit on `v0.6` permissive mix** (for Science sanity check):
   - Measured `k` (processed tokens per supervised tactic+EOS character);
   - Share of rows modified by target-preserving projection, collision rate, share dropped, and share of tactic identifiers surviving in context.
2. **Throughput & memory table (2× RTX 4090 DDP):**
   - Supervised chars/s, tokens/s, MFU, peak VRAM and ms/step for `R-LN-inj-165M`, `D-165M`, `D-330M` under both `adamw` and `muon`.
   - 2-node (4× RTX 4090) scaling check on `D-330M` or `R-LN-inj-165M`.
3. **Correctness gates:**
   - Micro-batch accumulation parity + DDP gradient parity;
   - Stop-and-resume parity (loss/grad/step trajectory matches continuous run);
   - Last-3 weight averaging + 4.37 driver v2 inference load smoke (no search run needed beyond verifying the averaged checkpoint loads into `pe_kvpolicy.py`).
4. **Window plan:** proposed final `(d_model, n_heads, n_blocks)`, `N` (re-checked via `1/√k`), total steps and node schedule for the 192 h (180 h net) 6–14 Jan window.

**Stop rules:**
- Stop and report immediately before spending further GPU-h if: (a) `D-330M` or `R-LN-inj-165M` OOMs on 24 GB RTX 4090 even with activation checkpointing + micro-batching; (b) DDP or resume parity fails; (c) NaN/Inf loss appears under `bf16` without GradScaler; or (d) projected prep cost would exceed the 40 GPU-h cap.
