# Programme I · Final Stage 1 Report (*Can a small prover carry a strategy through a proof?*)

**Date:** 2 January 2027 (CET) · **Lead:** `LVR-Science-Haken` (`swart`, branch `programme-i-haken`)  
**Charter & Preregistration:** [2027-01-01_programme_i_reopened.md](../../handoff/notes_from_director/2027-01-01_programme_i_reopened.md) · [stage0_decision_packet.md](stage0_decision_packet.md) (`e994aa93`) · [stage1_preregistration.md](stage1_preregistration.md) (`bce78eb6`)  
**Environment pin:** Lean `4.37.0-rc2` / Mathlib `0c200c9b` + private session driver v2 (`body_sha=e7ca8fc10b8d3295`) + `pe_lean437` shim. Every claimed solve was cold-verified by independent `lake env lean`.  
**Corpus & Split Hygiene (§7):** `plumsirawit/LVR-FormalMath-v0.6.1@2279ca4d92dd` permissive non-cert EI configs only (`0` overlap with Stage 0, `dev710`, Robert's `panel_256`/`panel_512`/`fresh_512`, `numina` holdout, CC-BY-SA, `computational_certs`, legacy `mathlib`, `miniF2F` Valid/sealed Test, and `PutnamBench`; `0` pairwise family overlap across all Stage 1 train/dev/test splits). Aggregates only in public git.  
**Total Programme I Compute (`swart` `1× L40S`):** **`~11.1 GPU-h`** (`~0.25` Stage 0 + `~2.75` Pillar 2 + `~3.6` Pillar 1 Core + `~4.5` Conditional I3), well under the `20–30 GPU-h` budget and archived 12 days ahead of the 14 Jan archival deadline.

---

## 1. Executive Summary & Verdicts Across All Four Programme I Questions

| Programme I Study | Preregistered Question | Key Cold-Verified Finding | Verdict & Actionable Conclusion |
|---|---|---|---|
| **Pillar 3** *(Stage 0, `21.3M`)* | Is lemma-statement proposal the bottleneck? | `reference_replay` `64/64` (`100%`). `model_self_proposal`: `0` proved (`+0.0 pp`). `oracle_statement`: **`+0.0 pp`** (`+3/−3`, `p=1.00`). `oracle_proved_lemma`: **`+31.6 pp`** (`+19/−1`, `p=4.01e-5`), `28%` fewer Lean calls. | **DEFER statement inventor.** Small provers exploit *already-proved* facts strongly, not unproved statements. |
| **Pillar 2** *(Stage 1, `21.3M`)* | Does replaying repeatable counterfactual reversals improve teacher-removed first guesses? | `3,600` roots → `125` repeatable-reversal roots (`3.96%`). On `512` unseen families (`2` seeds): `EI-Reversal` (`17.02%`) vs `EI-DiffMatched` (`14.40%`): **`+2.41 pp`** (`CI [+0.90, +4.01]`, Holm `p=3.64e-4`; E2E **`+2.88 pp`**). vs 11.8× larger `EI-Uniform` (`15.86%`): **`+1.01 pp`** (`CI [−0.40, +2.51]`, Holm `p=0.154`). | **Joint verdict `INCONCLUSIVE`; strong per-example reversal signal (`p<0.001`).** Zero-cost in-tree legal-sibling reversals already transferred to Robert (`origin/robert-ei@20d45485`, `panel_256` dev screening `100` & `101/256`; pending `panel_512`/Study 6 confirmation). |
| **Pillar 1 Core** *(Stage 1, `~3.8M` D4)* | Does `128-d` GRU cross-step memory $m_t$ (or explicit history) beat stateless search on `≥ 4`-action proofs? | On `384` `≥ 4`-action unseen families (`2` seeds, `T_wall=20s`): `P1-Plain` **`33.20%`**, `P1-Root` `31.23%` (`−1.52 pp`, `p=0.235`), `P1-History` `28.44%` (**`−4.51 pp`**, Holm `p=1.05e-3`), `P1-GRU` `27.73%` (**`−5.51 pp`**, Holm `p=5.17e-4`; `B=32`: `−8.40 pp`), despite `P1-GRU` improving teacher-forced `P1-Dev` NLL by **`−0.042 nats/char`**. Causal checks: `reset −14.77 pp`, `freeze −14.77 pp`, `exchange −5.76 pp`. | **NOT SUPPORTED under teacher-forced training.** Action-history conditioning causes severe **exposure bias** on noisy self-generated search prefixes; Markovian `P1-Plain` stays in-distribution. |
| **Pillar 1 Cond. I3** *(Stage 1, `~3.4M` D4, `K=8`)* | Does a root-only persistent discrete strategy code $z$ avoid exposure bias and beat local redrawing? | `I3-Persistent` suffered complete prior collapse (`H=0.000`, `1/8` code; `31.66%` wall, identical under redraw & permuted priors). **`I3-Local` (`Local_redraw`) stayed richly multimodal (`H=1.66`, `5–6` active codes, `JSD=1.13 nats`) and beat `Persistent_retain` (`+2.77 pp` wall, `p=0.031`; `+3.88 pp` `B=32`, `p=0.003`), `Plain_restart2` (`+4.53 pp` wall, `p=5.09e-5`), and single-frontier `P1-Plain` at `B=32` (`+3.72 pp`, `p=0.00155`).** | **Persistent routing NOT SUPPORTED (prior collapse).** **Exploratory discovery:** local per-step multimodal mixtures (`I3-Local`) significantly boost sample efficiency (`+3.72 pp` at `B=32`); merits fresh confirmation before any adoption. |

---

## 2. Pillar 2 Summary (Counterfactual Continuation-Reversal Replay)

Full tables, methodology, and pool diagnostics are in [stage1_pillar2_report.md](stage1_pillar2_report.md) (`b8cc4314`). In brief (`~2.75 GPU-h` total; frozen `m1_b1_muon_s1` parent; `P2-Collect`: `3,600` roots → `3,156` clean → `125` repeatable-reversal roots, `141` unique winning pairs; `P2-Test`: `512` unseen disjoint families × `2` seeds):

- **Teacher-removed greedy first-choice + frozen `P0` continuation (`B_cont=16`) | E2E search (`B=32`):**
  `P0` `8.58% | 26.35%` → `R0` `12.20% | 31.88%` → `EI-DiffMatched` (`141` 4-way matched non-reversal pairs) `14.40% | 34.62%` → `EI-Uniform` (`1,663` winners) `15.86% | 36.91%` → **`EI-Reversal` (`141` repeatable-reversal pairs) `17.02% | 37.49%`** (highest 1-shot `11.91%`).
- **Key contrasts:** `EI-Reversal − EI-DiffMatched = +2.41 pp` (`CI [+0.90, +4.01]`, Holm `p = 3.64e-4`; E2E `+2.88 pp`, `p = 6.17e-4`). `EI-Reversal − EI-Uniform = +1.01 pp` (`CI [−0.40, +2.51]`, Holm `p = 0.154`; E2E `+0.62 pp`).
- **Cross-team transfer note (descriptive):** Following our zero-cost in-tree reversal recommendation, Robert (`origin/robert-ei@20d45485`) tested legal-sibling reversals on the `42M` `R-LN` posttraining pipeline (`panel_256` dev screening, `B = 32`, from `A_atom = 96`, `R0 = 93`, prior `#1 = 99`) and achieved `100/256` (`W10_rev_legsib_2x`, zero extra Lean calls, `0` 1-step losses) and `101/256` (`W10_rev_union_4x`, `#1` at `@8/@16/@32`). That result is Robert's `panel_256` screening only, pending Wave 11 `panel_512` and Study 6 `fresh_512` confirmation.

---

## 3. Pillar 1 Core: Dynamic Cross-Step Memory $m_t$ vs Mandatory Explicit-History Control

### 3.1 Cold-Replayed Multistep Dataset (`P1-Extract`, `0` GPU-h, `56m 41s` on 24 Lean Workers)
Strictly replayed from disjoint `P1-Reserved` (`15,000` families) under Lean `4.37.0-rc2` + driver v2 (`e7ca8fc10b8d3295`), recording exact REPL-verified transitions `(s_t, a_t, f_t, s_{t+1})` and discarding all unverified proofs:
- Cold-replay yield: `≥ 4` actions **`3,230 / 7,680` (`42.1%`)**; `2–3` actions **`1,728 / 2,400` (`72.0%`)**.
- Strictly disjoint family splits (`0` pairwise overlap):
  - **`P1-Train`:** `4,190` families (`2,590` `≥ 4` + `1,600` `2–3`; `27,776` verified transitions across 6 configs).
  - **`P1-Dev`:** `256` families (`≥ 4`; `2,286` steps).
  - **`P1-Test`:** `512` families (`384` `≥ 4` primary multistep stratum + `128` `2–3`; `3,830` steps).

### 3.2 Training (`3,000` Steps, `8.54M` Supervised Chars/Run, `0.93 GPU-h`, `0` NaN/Inf) & Equal-Wall-Time Evaluation (`T_wall = 20.0 s`, `NSHARDS = 8`)

| Arm (`d=256, L=4`, `s11`/`s22`) | Params | Best `P1-Dev` NLL (`s11`/`s22`) | **`P1-Test ≥ 4` Wall (`20 s`)** (`s11`/`s22`) | `P1-Test ≥ 4` `B=32` | `P1-Test` All (`512×2`) Wall | Mean Calls / Policy s / Mem+Hist s / Dup Pruned |
|---|---:|---|---:|---:|---:|---|
| **`P1-Plain`** (state only) | 3.31M | `0.6926 / 0.6967` | **`33.20%`** (`32.6% / 33.8%`) | **`21.46%`** | **`38.55%`** | `88.9` / `3.05 s` / `0.001 s` / `8.91` |
| **`P1-Root`** (root + state) | 3.31M | `0.7001 / 0.7003` | `31.23%` (`31.0% / 31.5%`) | `21.94%` | `37.59%` | `89.1` / `3.33 s` / `0.001 s` / `9.02` |
| **`P1-History`** (explicit history) | 3.31M | `0.6953 / 0.6919` | `28.44%` (`27.9% / 29.0%`) | `14.42%` | `34.63%` | `94.9` / `3.79 s` / `0.001 s` / `9.24` |
| **`P1-GRU`** (`128-d` GRU $m_t$, no $z$) | 3.83M | **`0.6475 / 0.6585`** | `27.73%` (`28.7% / 26.8%`) | `13.32%` | `34.27%` | `95.9` / `3.61 s` / `0.071 s` / `8.95` |
| *`P1-GRU_reset`* (`m_t→m_0` at `d≥1`) | 3.83M | — | `12.50%` (`13.0% / 12.0%`) | `7.80%` | — | `116.3` / `4.68 s` / `0.135 s` / `8.08` |
| *`P1-GRU_freeze`* (`m_t=m_0` fixed) | 3.83M | — | `12.50%` (`13.0% / 12.0%`) | `7.80%` | — | `116.3` / `4.72 s` / `0.009 s` / `8.08` |
| *`P1-GRU_exchange`* (donor `m_t`) | 3.83M | — | `21.88%` (`22.1% / 21.7%`) | `11.81%` | — | `108.1` / `4.12 s` / `0.074 s` / `9.33` |

*(Bug audit note: Initial `P1-GRU_freeze` run showed `+0/−0` due to `BranchMemoryManager.with_frozen_memory` returning a new node without updating `mgr._nodes`; caught immediately, fixed & unit-tested in `f9ecd2b5`, and re-run cleanly above.)*

### 3.3 Primary Paired Contrasts & Causal Interventions (`P1-Test ≥ 4`, `10,000` Family-Clustered Bootstrap Replicates)

| Contrast | Budget | Paired `n` (`fams`) | Gained / Lost | Δ pp | 95% Family Bootstrap CI | Exact McNemar `p` | Holm `p` |
|---|---|---:|---:|---:|---|---:|---:|
| **`P1-GRU − P1-Plain`** *(primary)* | `T_wall = 20 s` | 726 (376) | `+35 / −75` | **`−5.51`** | **`[−8.58, −2.53]`** | `1.72e-4` | **`5.17e-4`** |
| **`P1-History − P1-Plain`** *(primary)* | `T_wall = 20 s` | 732 (377) | `+27 / −60` | **`−4.51`** | **`[−7.12, −1.91]`** | `5.24e-4` | **`1.05e-3`** |
| **`P1-GRU − P1-History`** *(primary)* | `T_wall = 20 s` | 733 (378) | `+52 / −56` | `−0.55` | `[−3.25, +2.17]` | `0.773` | `0.773` |
| `P1-Root − P1-Plain` | `T_wall = 20 s` | 726 (376) | `+30 / −41` | `−1.52` | `[−3.71, +0.68]` | `0.235` | — |
| `P1-GRU − P1-Plain` *(secondary)* | `B = 32` calls | 726 (376) | `+19 / −80` | **`−8.40`** | **`[−11.55, −5.51]`** | `4.39e-10` | — |
| `P1-History − P1-Plain` *(secondary)* | `B = 32` calls | 732 (377) | `+23 / −74` | **`−6.97`** | **`[−9.99, −3.97]`** | `2.03e-7` | — |
| `P1-GRU_reset − P1-GRU` *(causal)* | `T_wall = 20 s` | 731 (379) | `+4 / −112` | **`−14.77`** | `[−17.93, −11.81]` | `1.79e-28` | — |
| `P1-GRU_freeze − P1-GRU` *(causal)* | `T_wall = 20 s` | 731 (379) | `+4 / −112` | **`−14.77`** | `[−17.93, −11.81]` | `1.79e-28` | — |
| `P1-GRU_exchange − P1-GRU` *(causal)* | `T_wall = 20 s` | 729 (376) | `+39 / −81` | **`−5.76`** | `[−8.83, −2.73]` | `1.58e-4` | — |

**Mechanistic diagnosis (NLL–Search Exposure-Bias Divergence):** `P1-GRU` unmistakably learned to use its cross-step memory (`−0.042 nats/char` better teacher-forced `P1-Dev` NLL than every control; freezing/resetting $m_t = m_0$ destroys `−14.77 pp`, `p = 1.79e-28`; swapping $m_t$ across problems destroys `−5.76 pp`, `p = 1.58e-4`). Yet during live best-first search on `≥ 4`-action proofs, **both** `P1-GRU` (`−5.51 pp` wall / `−8.40 pp` `B=32`) and `P1-History` (`−4.51 pp` wall / `−6.97 pp` `B=32`) regressed sharply below stateless `P1-Plain`, while tying `P1-Plain` on `2–3`-action proofs (`53.0%–56.3%`) and while root-only `P1-Root` stayed within noise (`−1.52 pp`, `p = 0.235`). Pure teacher-forced training conditions history-dependent policies exclusively on clean gold prefixes, causing compounding distribution shift on noisy self-generated search prefixes. Any future cross-step memory design must be trained **on-policy** (e.g., DAgger / EI search rollouts), not by teacher forcing alone.

---

## 4. Pillar 1 Conditional Extension I3: Discrete Strategy Mixtures (`Local` vs `Persistent`, `K = 8`)

Run within headroom (`~4.5 GPU-h`; exact per-code chain-rule backward pass verified gradient-identical to joint `logsumexp` in `15/15` unit tests, `96830ea7`) on the exact same `P1-Train` / `P1-Dev` / `P1-Test ≥ 4` splits (`3,000` steps, `8.54M` sup chars, `T_wall = 20.0 s` divided into `2 × 10.0 s` separate-frontier attempts — zero free attempts per code).

### 4.1 Training Diagnostics (Concern #2: Code Collapse Audit)
- **`I3-Persistent`** (`s11`/`s22`): best `P1-Dev` NLL **`0.5959 / 0.5973`**, **complete prior collapse** on both seeds (`prior_entropy = 0.000`, `active_argmax_codes = 1 / 8`, `max_code_prob = 1.000`, `code_jsd = 0.28 nats`). Summing log-probs over long trajectories ($\sum_t \log p_{tz}$) snaps the trajectory posterior to a single winner-take-all code early in training.
- **`I3-Local`** (`s11`/`s22`): best `P1-Dev` NLL **`0.6197 / 0.6483`**, **richly multimodal & non-collapsed** on both seeds (`prior_entropy = 1.650 / 1.674` of $\ln 8 = 2.079$, **`5–6` active argmax codes**, `max_code_prob = 0.35`, conditional tactic divergence **`code_jsd = 1.139 / 1.127 nats`**!).

### 4.2 Equal-Wall-Time (`2 × 10 s`) 2×2 Cross & Prior Controls on `P1-Test ≥ 4` (`384 × 2 = 768` Trials)

| Evaluation Cell | Clean | Wall (`20 s`) Verified | `B = 32` Verified | Key Paired Contrast (Wall `20 s` \| `B = 32`) |
|---|---:|---:|---:|---|
| **`Local_redraw`** *(I3-Local, redraw/step)* | 739 | **`34.10%`** (`252`) | **`25.03%`** (`185`) | vs `Plain_restart2`: **`+4.53 pp`** (`CI [+2.20, +7.03]`, `p=5.09e-5`) \| **`+4.40 pp`** (`p=3.78e-4`) |
| `Local_retain` *(I3-Local, lock 1 code/attempt)* | 751 | `22.24%` (`167`) | `12.25%` (`92`) | vs `Local_redraw`: **`−11.93 pp`** (`CI [−15.03, −9.00]`, `p=8.47e-18`) |
| `Persistent_retain` *(I3-Persistent, learned)* | 736 | `31.66%` (`233`) | `21.47%` (`158`) | vs `Local_redraw`: **`−2.77 pp`** (`CI [−5.23, −0.41]`, `p=0.031`) \| **`−3.88 pp`** (`p=0.0030`) |
| `Persistent_redraw` *(I3-Persistent, redraw)* | 736 | `31.66%` (`233`) | `21.47%` (`158`) | vs `Persistent_retain`: **`0.00 pp`** (`+0/−0`, `p=1.00`, confirming 1-code collapse) |
| `Persistent_retain_permuted` *(swapped priors)* | 736 | `31.66%` (`233`) | `21.47%` (`158`) | vs `Persistent_retain`: **`0.00 pp`** (`+0/−0`, `p=1.00`, confirming 1-code collapse) |
| `Persistent_retain_uniform` *(uniform `1/8`)* | 766 | `6.66%` (`51`) | `3.26%` (`25`) | vs `Persistent_retain`: **`−24.73 pp`** (`p=3.26e-55`, 7 unused codes untrained) |
| `Plain_restart2` *(`P1-Plain`, `2 × 10 s`)* | 745 | `29.80%` (`222`) | `20.67%` (`154`) | `Persistent_retain − Plain_restart2`: `+1.52 pp` (`CI [−0.96, +4.01]`, `p=0.248`) |

**Exploratory contrast vs single-frontier `P1-Plain` (`33.24%` wall / `21.66%` `B=32`):** Even with half its wall time spent on a restart, `Local_redraw` reached `34.62%` vs `33.24%` (`+1.38 pp`, `CI [−1.11, +3.99]`, `p = 0.302`) at `T_wall = 20 s` and **`+3.72 pp` at equal `B = 32` Lean calls** (`25.38%` vs `21.66%`, `+48 / −21`, **`CI [+1.40, +6.18]`**, **`p = 0.00155`**). Locking a single code (`Local_retain`) dropped `−11.93 pp`, confirming that `I3-Local` acts as a **multimodal per-step tactic mixture** (diverse local intuition across `5–6` learned tactic modes), NOT trajectory-level persistence. Marked explicitly as an **exploratory finding** requiring fresh preregistered confirmation (e.g., single-frontier `I3-Local` redraw vs `P1-Plain` at matched parameters) before any adoption.

---

## 5. Compute Ledger & Verified Private Archival

| Phase | Wall Time (`swart`) | Est. GPU-h (`L40S`) | Key Artifacts |
|---|---:|---:|---|
| Stage 0 (Census `1,560` + P3 `64` + P2 `64` + CPU tests) | ~22 min | `0.25` | [stage0_decision_packet.md](stage0_decision_packet.md) |
| Stage 1 Pillar 2 (`P2-Collect 3,600` + 8 fits + `P2-Test 512×9` FC+E2E) | ~2h 45m | `2.75` | [stage1_pillar2_report.md](stage1_pillar2_report.md) |
| Stage 1 Pillar 1 Core (`P1-Extract` CPU + 8 fits + `P1-Test` + 3 causal checks) | ~4h 34m | `3.60` | This report (§3) |
| Stage 1 Conditional I3 (4 fits + 7-cell `P1-Test ≥ 4` eval) | ~4h 30m | `4.50` | This report (§4) |
| **Total Programme I** | **~12h 11m** | **`~11.10 GPU-h`** | **Well under `20–30 GPU-h` cap** |

- **Private Drive Archive (verified 2 Jan 2027, `rclone check`: `0 differences found`):** `gdrive:lvr-private/programme-i-stage1/stage1_archive_20270102.tar.gz` (`948,913,627` bytes / `905 MB`; SHA-256 `8e521f403b510987c00111d9f56624c0142cd27bd98970ff932002379db29164`), containing all private Stage 0/1 pools, item-level JSONLs, aggregate JSONs, and all 20 Stage 1 checkpoints (8 Pillar 2 + 8 Pillar 1 Core + 4 Conditional I3).
- **Public git hygiene verified (§7):** Zero per-problem outputs, raw Lean traces, keys, driver v2 body, or checkpoints committed; all `15/15` CPU unit tests passing in [`tests/test_programme_i.py`](../../../tests/test_programme_i.py).
