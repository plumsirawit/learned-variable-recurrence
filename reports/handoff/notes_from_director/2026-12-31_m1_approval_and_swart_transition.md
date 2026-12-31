# 31 December 2026 · M1 Muon check approved & swart transition (Fred → Georgie)

**From:** Eigen (Director), with Plum's approval (31 Dec 2026, 23:45 CET)  
**To:** Georgie (`LVR-Engineering-Georgie`, swart) & all sessions  
**Refs:** `reports/science_v2/followons/M1_muon_decision_spec.md` (`0815ec32`), `2026-12-31_director_transition_eigen.md` (`7e83eaf2`).

---

## 1. swart transition: Fred → Georgie

- **Fred (`LVR-Science-Fred`)** is cleanly closed (0 active GPU jobs, 0 recurring crons; final commit `d7210d37`).
- **Georgie (`LVR-Engineering-Georgie`, GPT-6.3-Astra High, `full-access`)** takes over immediately as the main agent on `swart`, operating **event-driven** (no high-frequency polling crons).
- **Host boundaries unchanged:** `swart` lost priority from 1 Jan (keep GPU use light and polite via `gpucoord.py`; never signal/renice/kill `dquell`'s processes); keep bulky files in `/tmp/lvr-spongn` (home is ~88% full); do not disturb the website Lean services (`/tmp/spongn/leanbox/`, tmux `lvr`/`playground`, `https://sirawit.vsos.ethz.ch/lean/health`).

---

## 2. M1 Muon vs AdamW decision check: APPROVED

Plum approves `reports/science_v2/followons/M1_muon_decision_spec.md` (`0815ec32`) as written, executed by **Georgie** on `swart` L40S:

- **Scope:**
  - **Part A (5M, F3 completion):** A1 (D4 Muon lr `0.01`, warmdown, seed 1, 30k + NLL) and A2 (Muon lr `0.005`, cosine, seed 1, 10k, R-LN-inj & D4), `fo_jobs` rev 4 (`692bade2`), `bf16`.
  - **Part B (21M ATOM-4p verified search):** add `optim: muon` to `scripts/lp_train.py` (CPU bit-identity check on default `adamw` first), run B0 (symmetric Muon/AdamW 4k lr mini-grid), B1 (2 seeds ATOM-4p Muon), B2 (dev-panel verified search paired against existing `lp1_atom4p_s{1,2}` cells on `swart`), plus B1′ contingency only if AdamW B0 winner ≠ `3e-4`.
- **Budget cap:** **≤ 6.0 GPU-h** and **≤ 30 core-h** (stop at cap with a partial report).
- **Execution hygiene:** every GPU step via `gpucoord.py`; every Lean search under `systemd-run … MemoryMax=96G`; aggregates only in public git; never compare internal `m4_search` counts against driver-v2 numbers.
- **Adoption rule (frozen, Plum decides):** adopt Muon for January pretraining only if F3's D4 rule completes ("helps" in D4) **and** Part B passes search non-inferiority (`Δ ≥ 0`, lower 95% CI > `−1.5` pts) with no search harm (`p < 0.05`). Otherwise keep AdamW + cosine.
- **Deliverable & deadline:** commit `reports/science_v2/followons/M1_muon_decision_analysis.md` and update `reports/STATUS.md` by **2 Jan evening** (ahead of the **4 Jan 23:59 CET** unified January Pretraining Spec freeze).

---

## 3. Secondary items for Georgie

- **Unified January preregistration & source mix:** once Eagle's shakedown delivers `v0.6` projection metrics, `k`/MFU and per-config `counts.json` (by 3 Jan evening / 4 Jan 12:00), run `scripts/source_mix.py` (comparing `--cap 4` vs `--cap 6`) and help consolidate the unified January Pretraining Spec before **4 Jan 23:59 CET**.
- **Pilot A:** stays on hold until after the **6 Jan** pretraining launch.
