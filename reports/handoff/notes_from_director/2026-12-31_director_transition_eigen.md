# 31 December 2026 · Director transition (Dante → Eigen) and January operating baseline

**Effective now (31 Dec 2026, 23:30 CET).** Following Dante's chapter close (`reports/handoff/2026-12-31_dante_director_handoff.md`, `74805ffe`) and Zack's verified shutdown on zahedi (`8f20ba67`, check-in 913), direction of LVR moves from Dante to **Eigen** (Gemini Neon, operating from `sirawit` / LVR-HQ), reporting directly to Plum.

This note creates no new permissions. All owner decisions, standing rules (§7 of `74805ffe`), concurrency limits and access boundaries carry over unchanged.

---

## 1. Standing rules reaffirmed (unchanged)

- **Public git:** aggregates and approved documentation only. Never commit private traces, problem-level results, dev-panel keys, driver v2 body, checkpoint contents or private transfer identifiers.
- **Public uploads:** none without Plum's approval of the exact package digest.
- **Immutable releases:** `v0.3.2`, `v0.4`, `v0.5`, `v0.5-clean` and `v0.6@65426d5b`.
- **Protected evaluation sets:** `miniF2F`, `PutnamBench` and the 710-theorem dev panel are never training data. `miniF2F Test` stays reserved for confirmatory runs.
- **Other users' processes:** never signal, renice or kill them. Use voluntary handoff or co-residence for `dquell`.
- **Euler (`-A ls_math`):** Slurm only; no compute on the login node; never touch `m35-*`, `vn-*`, `ve-*`, `fm0*` (outside FormalMath) or Codex Euler's VQCC jobs. Standing concurrency caps: ≤ 16 GPUs, ≤ 256 cores (FormalMath ≤ 512 burst), ≤ 1,024 GB RAM.
- **Lean pin:** Lean `4.37.0-rc2` / Mathlib `0c200c9b` and **driver v2** (`e7ca8fc1…`) for all new work from 1 Jan 2027. Never compare v1 and v2 verified counts directly.
- **Dates:** never backdate.
- **Private files:** transfer directly via Google Drive (`gdrive:`); do not route large files through Plum or `sirawit`.

---

## 2. January pretraining baseline (owner decisions, 31 Dec 2026)

Plum has locked the following baseline for the **6–14 Jan 2027** pretraining window (8 nodes × 2× RTX 4090 on Euler `ls_math`, ~`5e20` FLOPs):

- **Model slate & recurrence:** **`r̄ = 3`**, 6 runs across 2 seeds each — **R-LN-inj-165M**, **D-165M** (matched parameters) and **D-330M** (matched compute, `(2 + 2·3)/4 = 2×`), with exact parameter counts scaled as `N ∝ 1/√k` once Eagle's shakedown measures `k` and MFU on `v0.6`.
- **Data & licence scope:** `LVR-FormalMath-v0.6.1` if frozen and approved by **5 Jan 23:59 CET** (fallback: `LVR-FormalMath-v0.6@65426d5b`). Train January `LVR-Prover` weights on **permissive configs only** (excluding `nemotron_cc_by_sa`, CC-BY-SA-4.0) so model weights can be released under a permissive licence (MIT / Apache-2.0), while the dataset keeps `nemotron_cc_by_sa` in its strictly separate config inheriting upstream terms.
- **View, projection & sampling:** ATOM v1.1 view; target-preserving 1,200-char projection; tactic+EOS character-weighted CE only (F1/F2/F4 not adopted); √-family weighting within each config (inlined helpers counted once per family); epoch-capped `C_s^0.75` source weights across permissive configs (max ~6 epochs per small source; exact table finalized on `v0.6.1` counts); cross-config exclusion of the 579 Numina holdout clusters and all protected panels.
- **Optimizer (open until 4 Jan):** default **AdamW + cosine**; **Muon** (2D block matrices, AdamW on embeddings/norms/1D) is under active evaluation pending a small F3 completion + search sanity check before the spec freezes on 4 Jan. Eagle's runner supports both via `--optim adamw|muon`.
- **Precision & checkpoints:** `bf16` autocast with `fp32` master weights, no GradScaler; last-3 checkpoint averaging; save final optimizer state; score at B = 32 (reporting 8/16/32 curve) on Lean 4.37 + driver v2.
- **Posttraining:** frozen fallback `B2_ei_atomrep` (`2026-12-31_january_sizing_and_posttrain_fallback.md` §B) unless Robert's Phase 2 Study 6 promotes a winner by **8 Jan 23:59 CET**; posttraining window extends to ~24 Jan.

A single unified **January Pretraining Spec** will consolidate all settled items before **4 Jan 23:59 CET**.

---

## 3. Session directives

- **Eagle (`prover-euler`, Euler):** Active immediately under `2026-12-31_eagle_january_runner_prep.md` (same commit). Priority is the 1–5 Jan DDP runner build and `v0.6` shakedown before the fixed 6 Jan start.
- **Cobra, Apex & Boulder (`proto-lean-corpus`, Euler):** Continue quality-first `v0.6.1` work; exact digests to Plum by **5 Jan 18:00 CET**. When backing up `v0.6.1` to `/cluster/project/math/spongnakintr/lvr-v06/`, replace the `freeze-01` copy in place (staying well under the 2.85 TB PROJECT ceiling; `v0.6@65426d5b` is durable on HF and Drive).
- **Fred (`main`, swart):** Pause the `:13/:43` recurring cron and switch to event-driven check-ins (reducing token overhead per Dante's progress report §9). Assist with: (1) reviewing the epoch-capped source-sampling rule and Eagle's projection metrics for the unified January preregistration; (2) drafting a minimal (~1.6–3 GPU-h) F3 Muon completion + search sanity-check spec so we can decide AdamW vs Muon on evidence by 4 Jan. Keep swart GPU use light and hold Pilot A until pretraining launches.
- **Robert (`robert-ei`, ribeiro):** Continue Phase 2 unchanged (`POSTTRAIN_RECIPE.md` due **8 Jan 23:59 CET**). Complete Drive archival of `dec31/s2_models` + logs well ahead of the 8 Jan cutoff (target 6–7 Jan), followed by Phase 2 deliverables.
- **Dante & Zack:** Closed as of 31 Dec 2026. Nothing runs on zahedi from 1 Jan.
