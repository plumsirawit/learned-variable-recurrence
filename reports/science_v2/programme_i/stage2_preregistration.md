# Programme I · Stage 2 Preregistration

**Frozen:** 2 January 2027 (CET) · **Lead:** `LVR-Science-Haken` (`swart`, branch `programme-i-haken`)  
**Authorized by:** Sirawit Pongnakintr ("Plum") & Eigen (Director), following Stage 1 completion ([stage1_report.md](stage1_report.md), `5d69dce4`, merged to `main`).  
**Hard Compute Cap:** **`≤ 15.0 GPU-h` total** on `swart` (`1× NVIDIA L40S`), with final aggregate report pushed to `origin/programme-i-haken` and private Stage 2 artifacts archived to `gdrive:lvr-private/programme-i-stage2/` well before **14 January 2027**.

---

## 1. Global Pins, Fresh Disjoint Stage 2 Split (`S2-Test`), and Guardrails

1. **Lean & Verification Pin:** Lean `4.37.0-rc2` / Mathlib `0c200c9b` + private session driver v2 (`body_sha=e7ca8fc10b8d3295`, enforced at startup) + `pe_lean437` shim. Only independent cold full-file `lake env lean` proofs count (`0` credit for unverified REPL closes).
2. **Fresh Disjoint Stage 2 Test Panel (`S2-Test`, `N = 512` Cold-Verified `≥ 4`-Action Independent Families):**
   - Extracted deterministically (`seed = 2027010202`) from `plumsirawit/LVR-FormalMath-v0.6.1@2279ca4d92dd` permissive non-cert configs (`lwm_filtered`, `stp_lean`, `workbook`, `numina`, `goedel_v2`, `nemotron_cc_by`), requiring cold Lean `4.37.0-rc2` + driver v2 verification of a `≥ 4`-action proof for every included theorem.
   - **Mandatory `0` Family Overlap Verified Before Any Evaluation:** Strictly disjoint from ALL Stage 0 families (`1,568`), ALL Stage 1 pools (`P2-Collect`, `P2-Test`, `P2-ATOM-Replay`, `P1-Reserved` including `P1-Train`/`P1-Dev`/`P1-Test`), `dev710`, Robert's `panel_256`/`panel_512`/`fresh_512`, `numina_competition_family_holdout`, `nemotron_cc_by_sa`, `computational_certs`, legacy `mathlib`, `miniF2F` (Valid & sealed Test), and `PutnamBench`.
3. **§7 Public Git Hygiene & `swart` Non-Interference:** Commit and push aggregates, code, unit tests, and design docs only to `origin/programme-i-haken`. Keep all private logs/pools/checkpoints mode `600/700` in `/tmp/lvr-spongn/programme_i/stage2/`. Never touch `/tmp/spongn/leanbox/`, Georgie's `main` checkout, or other users' processes.

---

## 2. Track 2A (Primary) — Single-Frontier Confirmation & Transfer of `I3-Local` Per-Step Multimodal Mixture

### 2.1 Motivation from Stage 1
In Stage 1's conditional I3 study, `I3-Persistent` suffered complete prior collapse (`H = 0.000`), whereas **`I3-Local` (`Local_redraw`)** maintained `5–6` active modes (`H = 1.66`, `code_jsd = 1.13 nats`) and beat single-frontier `P1-Plain` by **`+3.72 pp` (`p = 0.00155`) at `B = 32` Lean calls** even while giving up half its wall time to a forced restart. Track 2A cleanly confirms or refutes that exploratory finding under **single-frontier search** with strict parameter matching and entropy/temperature controls, then tests transfer to a real **`21.3M` `R-LN` prover**.

### 2.2 Part 2A-1 — Single-Frontier `~3.4M` D4 Confirmation (`3` Seeds: `s11, s22, s33`; Est. `~5.4 GPU-h`)
- **Models (parameter-matched within `0.7%`, identical `P1-Train` `4,190`-family stream, `3,000` steps, `8.54M` sup chars, AdamW `lr=3e-4`, `300` warmup, cosine to `3e-5`, best `P1-Dev` checkpoint):**
  - **`Plain-PM`**: `ConditionedCharDecoder` (`d=256, L=4, h=8, ffn=1056`, `~3.38M` params), `3` seeds (`s11, s22, s33`).
  - **`I3-Local`**: `DiscreteStrategyMixturePolicy` (`d=256, L=4, h=8, ffn=1024, K=8`, `std=0.02` init, `3.40M` params), `3` seeds (`s11, s22` from Stage 1 + fresh `s33`).
- **Single-Frontier Evaluation Arms on `S2-Test` (`512 × 3 = 1,536` paired trials, NO forced restarts, `state_only` dedup, `k = 8`, `NSHARDS = 8`):**
  1. **`Plain-PM (T=1.0)`**: Standard baseline (row 0 greedy, rows `1..7` multinomial at `T = 1.0`).
  2. **`Plain-PM (T=1.2)`**: Higher-temperature diversity control (row 0 greedy, rows `1..7` at `T = 1.2`).
  3. **`Plain-PM (T=1.4, p=0.95)`**: High-entropy nucleus diversity control (row 0 greedy, rows `1..7` at `T = 1.4, top-p = 0.95`).
  4. **`I3-Local (learned)`**: Single-frontier per-step mixture (row 0 greedy under `argmax_z w_z`, rows `1..7` drawing `z_i ~ p_phi(z | s_0)` independently per candidate at `T = 1.0`).
  5. **`I3-Local (uniform)`**: Causal control drawing `z_i ~ Uniform(1..8)` per candidate (isolates learned root prior vs uniform multimodal mixing).
  6. **`I3-Local (locked-1)`**: Causal control locking single `z = argmax_z w_z` across all candidates & steps (isolates multimodal mixing vs single-code capacity).
- **Co-Primary Endpoints & Verdict Rules:**
  - Record BOTH **equal active search wall time (`T_wall = 20.0 s`)** AND **equal Lean calls (`B = 32`)** simultaneously on `S2-Test` (`1,536` paired trials).
  - Primary contrasts: `I3-Local (learned)` against each of the three `Plain-PM` diversity controls (`T=1.0`, `T=1.2`, `T=1.4/p=0.95`) with **Holm-Bonferroni correction** (`α = 0.05`, `10,000` family-clustered bootstrap replicates, exact two-sided McNemar), plus causal contrast `I3-Local (learned) − I3-Local (locked-1)` and prior-attribution contrast `I3-Local (learned) − I3-Local (uniform)`.
  - **Minimum meaningful lift:** **`+2.0 pp`**.
  - **Supported:** `I3-Local (learned)` beats ALL three `Plain-PM` diversity controls with `Δ ≥ +2.0 pp`, 95% CI lower bound `> 0`, Holm `p < 0.05` on `B = 32`, is non-inferior or positive at equal `T_wall = 20.0 s` (`CI_low > −1.0 pp`), AND beats `I3-Local (locked-1)` with `CI_low > 0`.
  - **Not Supported:** `I3-Local (learned)` fails to beat the best `Plain-PM` diversity control (CI upper bound `< +2.0 pp` on both `B = 32` and `T_wall = 20 s`), or fails to beat `locked-1`.

### 2.3 Part 2A-2 — `21.3M` `R-LN` Transfer Check (Est. `~2.3 GPU-h`, Run if Part 2A-1 Confirms `≥ +2.0 pp` on `B = 32` or `T_wall = 20 s`)
- **Parent:** Frozen `m1_b1_muon_s1` (`21.3M` ATOM Muon `R-LN`, `d = 640, r = 3, goal_max = 1200`).
- **Matched arms (`2` seeds `s11, s22`, `1,000` steps on `P1-Train`, batch `16` trajectories, `lr = 3e-5` backbone / `3e-4` fresh adapter, cosine decay, best `P1-Dev` checkpoint):**
  1. **`RLN-Plain`**: Plain fine-tune of `m1_b1_muon_s1` (`K = 1`), evaluated at `T = 1.0` and `T = 1.2`.
  2. **`RLN-LocalK8`**: Lightweight `K = 8` local-mixture adapter (`StateEncoder` + `prior_head` + `code_emb` initialized at `std = 0.02`, zero-centered residual injection into `TacGen` embeddings) trained with exact per-code local log-sum-exp NLL, evaluated single-frontier on `S2-Test` (`512 × 2 = 1,024` trials) at `T_wall = 20.0 s` and `B = 32` (+ `locked-1` / `uniform` causal check if positive).

---

## 3. Track 2B (Conditional, Run if `≥ 4.0 GPU-h` Headroom Remains Inside the `15.0 GPU-h` Cap) — On-Policy EI Rescue of `P1-GRU`

- **Question:** Stage 1 showed that teacher-forced `P1-GRU` (`−5.51 pp`) and `P1-History` (`−4.51 pp`) regressed below `P1-Plain` due to exposure bias on self-generated search prefixes. Does **on-policy EI fine-tuning** on cold-verified self-generated search trajectories close the exposure-bias gap and rescue cross-step memory?
- **Protocol (Est. `~3.0 GPU-h`):**
  1. **On-policy collection:** Run best-first search (`B = 32` Lean calls, `k = 8`, driver v2) on `1,500` `≥ 4`-action `P1-Train` roots using Stage 1 `P1-GRU` and `P1-Plain` (`s11, s22`), banking all cold-verified self-generated search trajectories `(s_t, a_t, f_t, s_{t+1})` (containing authentic on-policy prefixes and detours).
  2. **Matched on-policy EI fine-tuning (`2` seeds `s11, s22`):** Fine-tune both `P1-GRU → P1-GRU-OnPolicy` and `P1-Plain → P1-Plain-OnPolicy` for `500` identical updates (`50%` own cold-verified on-policy trajectories + `50%` gold `P1-Train` replay, AdamW `lr = 1e-4` cosine to `1e-5`, `clip = 1.0`, `bf16`).
  3. **Evaluation on `S2-Test` (`512 × 2 = 1,024` trials, `T_wall = 20.0 s` and `B = 32`):** Compare `P1-GRU-OnPolicy` vs `P1-GRU` (exposure-bias recovery), `P1-GRU-OnPolicy` vs `P1-Plain-OnPolicy` (head-to-head with matched on-policy EI!), and `P1-GRU-OnPolicy_freeze` (causal memory check).
  - **Success criterion:** `P1-GRU-OnPolicy` must beat `P1-Plain-OnPolicy` by `≥ +2.0 pp` (`95% CI_low > 0`, McNemar `p < 0.05`) on `S2-Test` AND collapse under `freeze`.

---

## 4. Stop Criteria & Archival
- **Hard stop:** Stop immediately on NaN/Inf or if cumulative Stage 2 GPU usage approaches **`15.0 GPU-h`**.
- **Archival:** Push final aggregate report `reports/science_v2/programme_i/stage2_report.md` to `origin/programme-i-haken` and archive all private Stage 2 pools/logs/checkpoints to `gdrive:lvr-private/programme-i-stage2/` with `rclone check` verification before 14 January 2027.
