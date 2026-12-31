# Chapter Close · Robert (Science on `ribeiro`) · 2026-12-31

- **Author:** Robert (`origin/robert-ei`) · **Timestamp:** 2026-12-31 17:30 CET
- **Scope:** Handoff summary closing the 28–31 Dec chapter for the incoming January director. Aggregates only.

---

## 1. What the Phase 1 Audit and 31 Dec Study Established

- **Phase 1 independent audit ([`AUDIT.md`](AUDIT.md), `ce777563`):** Verified all 159 Drive archives (`8,297,990,440` B), `handoff-final.tar.gz` (`57000149…`), `SHA256SUMS` (`cc7832ed…`), and 1,047/1,047 internal manifest files; reproduced every headline table and 20,000-draw paired bootstrap CI in Ralph's `JANUARY_RECIPE.md` (`62a8b255`). Established two root-cause corrections:
  1. **Loss-normalization mismatch caused Ralph's forgetting collapse:** Pretraining and C1b use whole-batch character-weighted CE (`sum(CE)/total_chars`); Ralph's EI trainers used per-tactic sequence-mean loss, amplifying non-executable `ALL` fragments (`by` = `22.7%` of A+x rows vs `1.8%` of chars) ~10–12×, tripling grad norms (`0.50 → 1.56`), and clipping `506–509/512` steps.
  2. **Hidden `ALL → ATOM` confound in `d1-tmix` vs `d1-tax`:** Verified search tactics were 100% executable while `ALL` replay/A+x contained `23–28%` fragments, with no 512-step pure-replay control.
- **31 Dec owner-directed posttraining study ([`DEC31_POSTTRAIN.md`](DEC31_POSTTRAIN.md), `fe0c336a`):** Selected **`B2_ei_atomrep`** strictly on disjoint v0.3.2 panels (512 steps, `peak = 1e-5`, `warm64-flat384-cool64`, resumed AdamW, deterministic whole-batch char-weighted CE, `16` shuffled verified EI + `48` `ATOM`-filtered replay; dead-end `'O'` DPO hurt because `'O'` edges contain valid moves). Posttrained 6 Programme C parents (`R-LN-42M`, `D8-42M`, `D8-84M` × 2 seeds; `0.19 GPU-h`) and evaluated all 12 checkpoints on Lean `4.37.0-rc2` / Mathlib `0c200c9b` (`B = 8`, seed 41, `0` integrity faults across `13,920` cold-verified searches):
  - **miniF2F Valid (1,464 cases):** `266 → 324` (`18.17% → 22.13%`, **`+3.96 pp [+2.39, +5.67]`**, 6/6 models & 3/3 archs CI > 0; `R-LN-42M` `18.24% → 23.57%`).
  - **miniF2F Test (1,464 cases):** `269 → 317` (`18.37% → 21.65%`, **`+3.28 pp [+1.78, +4.92]`**, 6/6 models & 3/3 archs CI > 0; multistep proofs `20 → 39`; search ~30% faster).
  - **PutnamBench (672 targets, 667 elab, 4,032 cases):** `0 → 3` (`+3/−0`, `+0.07 pp [0.00, +0.22]`; union `0 → 1`; stalled searches cut `2×–4.4×`).

---

## 2. Phase 2 Status & Schedule (`1–8 Jan 2027`)

Preregistered in [`PHASE2_PLAN.md`](PHASE2_PLAN.md) (`76208994`); deliverable **`reports/robert/POSTTRAIN_RECIPE.md`** due **2027-01-08 23:59 CET**.

- **Study 0 (Driver v2 gate) — PASS (31 Dec, `ec332c63`):** Verified relayed `driver_body_437_v2.lean` (`e7ca8fc10b8d3295…`, kept outside Git). Eagle's `pe_driver437_test.py` matched **22/22** replies and **12/12** `E` texts (`0` `abortTactic`-only). GPU smoke on 16 Dec 31 `R-LN-42M` false closes + 16 verified controls gave `21/32` verified (`0` false closes, recovering `5/16` former false closes; `r_test = 6` clean; `472` `E` + `238` `P` calls with `0` empty error texts).
- **Study 1 Wave 1 (`R-LN-42M s1`, Lean 4.37 + driver v2, `panel_256`, `B = 32`) — DONE (31 Dec, `2.23 GPU-h`):**

| Model (`panel_256`, v2, `B = 32`) | Wall | `@8` | `@16` | `@32` | `fcls` | `multi` | `div` | `acc` | vs `P0` `@8` | vs `P0` `@32` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| `P0` parent (`r_test = 3`) | 25.9m | 65 | 80 | 90 | 1 | 25 | 5.185 | 17.95% | — | — |
| `R0_512` (512u pure `ATOM` replay) | 17.4m | 79 | 87 | 92 | 2 | 32 | 6.895 | 22.13% | `+5.47 pp` (`p=0.001`) | `+0.78 pp` (`p=0.79`) |
| `B2_dec31` (512u off-pol EI + `ATOM`) | 18.5m | **81** | **89** | **96** | 1 | 32 | 6.884 | 21.38% | **`+6.25 pp`** (`p=0.002`) | `+2.34 pp` (`+10/−4`) |
| `A_atom_1024` (1,024u pure `ATOM` rep) | **16.3m** | 77 | 87 | **96** | 0 | **36** | **7.018** | **22.64%** | `+4.69 pp` (`p=0.023`) | `+2.34 pp` (`+12/−6`) |
| `P0` parent (`r_test = 6`, zero-shot) | 47.5m | 57 | 70 | 72 | 1 | 23 | 5.146 | 17.03% | `−3.12 pp` (`p=0.13`) | `−7.03 pp` (`p=0.0001`) |

  - **Key takeaway:** At `B = 8`, pure `ATOM` replay (`R0_512`) jumps `+5.47 pp` via diversity/speed; at `B = 32`, `P0` nearly catches `R0_512` (`90` vs `92`), while `A_atom_1024` saturates `ATOM` NLL (`ΔNLL_ATOM = −0.0182` vs `−0.0174` at 512u) and matches `B2_dec31` (`96/256`). Thus our **dual starting-point design** (testing every Phase 2 candidate on both `P0` and `A_atom_1024`, requiring beats over `A_atom_1024` + matched `R0` at `B = 32`) is essential to isolate genuine EI/RL lift for January's `ATOM v1.1` parents. False closes fell from `19–24%` (v1) to `1.1%` (`5/451` closures, `0` integrity faults).
- **Remaining schedule:** **31 Dec night–2 Jan:** Study 1 (Wave 2 `acq_2048` `B = 32` `div` on-policy v2 collection with `--trace-all --log-fail` on `P0` & `A_atom` — **running now**; Round 1–3 multi-round EI + 1-pass simplification). **2–3 Jan:** Study 2 (dose, LR, replay ratio, exposure cap, **fresh vs resumed AdamW**). **3–4 Jan:** Study 3 (depth-agnostic `R-LN` at `r̄ = 3` and `r̄ = 6` with matched `r6` replay parent). **4–5 Jan:** Study 4 (error-aware DPO/unlikelihood strictly on real Lean `E`/`P` errors + optional verified-terminal RLOO pilot). **5–6 Jan:** Study 5 (NanoProof matchmaker difficulty weighting vs uniform at matched compute). **6–8 Jan:** Study 6 (freeze winner on `panel_512`, confirm on untouched `fresh_512`/`fresh_384` across seeds & depths, locked `miniF2F Valid` v2 transfer check, deliver `POSTTRAIN_RECIPE.md` + Euler 100M compute estimate & promotion gate).

---

## 3. `ribeiro` Host State, Custody & Drive Archival Plan (Before 8 Jan)

- **Active job:** Study 1 Wave 2 (`acq_2048`, `B = 32`, `div cap = 2`, 18 dynamic shards, Lean 4.37 + driver v2, `P0` then `A_atom`, est. `~4–4.5 h`). Total GPU compute logged on 31 Dec so far: `8.29 GPU-h` (Dec 31 study) + `2.25 GPU-h` (Phase 2 Study 0 + Wave 1).
- **GPU sharing (`dquell`):** Voluntary empty-CUDA-context handoff only (`handoff.sh`, yielded cleanly in `4.4 s`); zero signals/renice/kills. `ribeiro` reservation runs through **2027-01-08 23:59 CET**; no compute after cutoff.
- **Local storage & hygiene:** `4.6 TiB` free on `/tmp` (`dec31` `14 GiB`, `dec31/s2_models` `1.3 GiB`, `phase2` `1.5 GiB`); only `374 MiB` free on home (keep all runtime files under `/tmp`). All former Ralph launchers and STOP guards remain untouched and stopped.
- **Immutable custody:** Local `dec31/s2_models` (`1.3 GiB`, 6 posttrained checkpoints for `LVR-Prover-v0-EI`) is frozen and untouched pending Plum's digest approval. Disjoint v0.3.2 pools (`acq_2048`, `panel_512`, `fresh_512`/`fresh_384`) have `0` overlap with `miniF2F`, `PutnamBench`, `dev710`, or the 5 excluded certificate families.
- **Mandatory Drive archival before 8 Jan (into Robert's dedicated private `robert` folder next to Ralph's EI folder, with `SHA256SUMS`):**
  1. `dec31/s2_models` (all 6 posttrained checkpoints) + their training logs, `stats.json`, optimizer/config receipts, and Dec 31 benchmark result archives (not yet uploaded — queued for archival during Phase 2, well before 8 Jan).
  2. Phase 2 frozen winner checkpoints, training logs, v2 `acq_2048` traces/error pools, `fresh_512` & `Valid` v2 evaluation results, and `PHASE2` scripts/manifests.

---

## 4. Open Risks & Notes for the Incoming January Director

- **Risks:** (1) *`ALL → ATOM` confound* — Wave 1 proved `1,024u` pure `ATOM` replay ties off-policy `B2` at `B = 32`; Phase 2 must beat `A_atom` on-policy to justify January posttraining. (2) *Optimizer state on averaged checkpoints* — January pretraining averages last-3 checkpoints (no matched AdamW); Study 2 explicitly tests fresh vs resumed AdamW. (3) *Loop depth `r̄ = 6` vs `3`* — zero-shot `r_test = 6` on an `r̄ = 3` parent loses `−7.03 pp`; Study 3 will adapt a matched `r̄ = 6` parent before comparing recipes. (4) *Residual `~1%` v2-vs-cold discrepancies* (e.g. tactic-state `linarith` diffs): cold verification remains mandatory as sole accept gate. (5) *Host `/tmp` ephemerality*: archive `dec31/s2_models` + logs and Phase 2 deliverables to Drive with checksums by 7–8 Jan.
- **Director handoff pointers:** Read [`reports/robert/STATUS.md`](STATUS.md) (daily CET updates, newest first) on `origin/robert-ei`. Keep `driver_body_437_v2.lean` (`e7ca8fc10b8d3295…`) strictly out of Git; never compare v1 and v2 counts directly. `miniF2F Test` remains sealed unless Plum/Director explicitly authorize a confirmatory run; no HF uploads without Plum's exact-digest approval.
