# Programme I · Stage 1 Preregistration

**Frozen:** 1 January 2027 (CET) · **Lead:** `LVR-Science-Haken` (`swart`, branch `programme-i-haken`)  
**Authorized by:** Sirawit Pongnakintr ("Plum") & Eigen (Director), following [Stage 0 First Decision Packet](stage0_decision_packet.md) (`e994aa93`).  
**Scope:** Two bounded small-model pilots (**Pillar 2** first, **Pillar 1** second; **`~20–30 GPU-h` total** on `swart` `1× L40S`, 2–13 Jan 2027; archival by 14 Jan ahead of `swart` end-of-access on 15 Jan). **Pillar 3 lemma-statement invention is deferred** per Stage 0 (`oracle_statement`: `+0.0 pp`, `p = 1.00`).

---

## 1. Global Pins, Split Custody, and Non-Interference

1. **Lean & Verification Pin:** Lean `4.37.0-rc2` / Mathlib `0c200c9b` + private session driver v2 (`body_sha=e7ca8fc10b8d3295`, enforced at startup) + `pe_lean437` compatibility shim. Only an independent cold full-file `lake env lean` proof counts as a verified solve (`0` credit for unverified REPL closes).
2. **Corpus Pin:** `plumsirawit/LVR-FormalMath-v0.6.1@2279ca4d92dd`, permissive non-certificate EI-eligible configurations only (`lwm_filtered`, `stp_lean`, `workbook`, `numina`, `goedel_v2`, `nemotron_cc_by`, `formalpedia_core`, `left_to_solve`, `research_libs`). Strictly exclude `nemotron_cc_by_sa`, `computational_certs`, legacy `mathlib` (`100%` null after-states & Robert exclusion overlap), and `numina_competition_family_holdout == True`.
3. **Mandatory Exclusion Filters (Zero Overlap Verified Before Extraction):**
   - `miniF2F` Valid & permanently sealed `miniF2F` Test; `PutnamBench`;
   - `dev710` (`lvr_dev710_exclusions_sha256_v1`);
   - Robert's `panel_256`, `panel_512`, `fresh_512` (`lvr_panel_exclusions_sha256_v1`);
   - All `1,568` Stage 0 manifest families (`stage0_exclusions_sha256.json`, generated deterministically from `v061_stratified_manifest_1500.parquet`).
4. **Strict Disjoint Stage 1 Family Partition:** Partition strictly at the independent theorem-family level (`(config, family_id)` + `problem_cluster_id` + normalized statement/decl/rel SHA-256 hashes) so every train, dev, and test pool across Pillar 2 and Pillar 1 has **`0` overlapping families**:
   - `P2-Collect` (`3,600` families) ∩ `P2-Test` (`512` families) = ∅
   - `P1-Train` (`≥ 4,000` families) ∩ `P1-Dev` (`256` families) ∩ `P1-Test` (`512` families) = ∅
   - `P2-Test` ∩ `P1-Test` = ∅, `P2-Test` ∩ `P1-Train` = ∅, `P1-Test` ∩ `P2-Collect` = ∅.
5. **§7 Public Git Hygiene & `swart` Non-Interference:** Commit and push aggregates, code, unit tests, and design docs only to `origin/programme-i-haken`. Keep all item-level logs, pools, traces, and checkpoints mode `600/700` in `/tmp/lvr-spongn/programme_i/stage1/` and archive to `gdrive:lvr-private/programme-i-stage1/` by **14 Jan 2027**. Never touch Euler production runs, Georgie's `main` checkout, `/tmp/spongn/leanbox/`, or other users' processes.

---

## 2. Pillar 2 — Counterfactual Continuation-Reversal Replay (`~5–8 GPU-h`, Run First)

### 2.1 Question & Frozen Parent
Does directing a fixed posttraining update budget toward **repeatable counterfactual continuation reversals** improve a frozen student's **first-choice tactic without reranking or search feedback** on unseen theorem families, relative to uniform verified EI and difficulty-matched replay?  
**Parent policy:** Frozen **`m1_b1_muon_s1`** (`21.3M` ATOM-trained Muon `R-LN`, `r = 3`, `goal_max = 1200`).

### 2.2 Immutable Counterfactual Collection Pool (`P2-Collect`, `3,600` Families)
- Sample `3,600` independent multistep (`≥ 2` reference actions) families deterministically (`seed = 20270102`) from high-cold-yield eligible configs (`lwm_filtered`, `stp_lean`, `workbook`, `numina`, `goedel_v2`, `nemotron_cc_by`), targeting `50%` in `2–3` actions and `50%` in `≥ 4` actions.
- **Exact collection protocol per root:**
  1. Freeze the proposal policy's ranking over the top **`4` deduplicated candidates** (`k_proposal = 12`, `temp = 1.0`, `proposal_seed = 7331`) BEFORE any Lean call.
  2. Test each candidate in the original Lean context.
  3. For each executable open candidate, run **`2` paired continuation seeds (`101`, `102`)** under the frozen parent policy with **`B_cont = 16` Lean calls** (`k = 4`, `temp = 1.0`) and independent cold full-file verification on every closure.
  4. Separate `verified`, `unverified_close`, `parse_error`, `exec_error`, `budget_exhausted`, and `infra_fault`. Exclude any root with an `infra_fault` on any candidate or continuation by this fixed pre-collection rule. Never train on exhausted branches as false mathematical claims.
- **Stop-early feasibility gate:** If `P2-Collect` yields **`< 100` clean repeatable-reversal roots** (Stage 0 rate `6.9%` projects `~248`), stop Pillar 2 and report yield only without expanding collection.

### 2.3 Matched-Budget Replay Arms (`2` Training Seeds: `s1 = 11`, `s2 = 22`)
All fine-tuned arms start from identical frozen `m1_b1_muon_s1` weights, fresh AdamW (`peak lr = 1e-5`, betas `(0.9, 0.95)`, `wd = 0.01`, `clip = 1.0`, `bf16` autocast / `fp32` master weights), **`256` deterministic updates** (`32` linear warmup, `192` flat, `32` linear cooldown), global batch **`64`**, whole-batch character-weighted cross-entropy on tactic+EOS positions only, and identical supervised-character budget:

| Arm | Batch composition (`64` examples/step) | What it isolates |
|---|---|---|
| `P0` | *(unchanged frozen parent)* | Baseline first-choice & search accuracy |
| `R0` | `0` pool + `64` disjoint eligible `v0.6.1` `ATOM` replay | Pure `ATOM` replay drift |
| `EI-Uniform` | `16` uniform over ALL cold-verified winning root `(s_0, a*)` pairs in `P2-Collect` + `48` `ATOM` replay | Ordinary verified EI baseline |
| `EI-DiffMatched` | `16` non-reversal verified winning root `(s_0, a*)` pairs matched to `EI-Reversal` on `(config, length stratum, executable candidate count, parent log-prob quartile)` + `48` `ATOM` replay | Difficulty & opportunity control (report exact unmatched coverage & repetition) |
| `EI-Reversal` | `16` repeatable-reversal winning root `(s_0, a_win)` pairs (lower-ranked executable move winning on BOTH seeds `101` & `102` while higher-ranked executable move exhausts on BOTH seeds) + `48` `ATOM` replay | Targeted disagreement replay |

Report exact pool sizes, unique `(s_0, a)` targets, repetition rates, and collection cost alongside cheaper ordinary EI (`1` candidate/root equivalent).

### 2.4 Unseen Evaluation (`P2-Test`, `N = 512` Independent Families) & Decision Rule
- `P2-Test`: `512` independent multistep families (`256` in `2–3` actions + `256` in `≥ 4` actions), cold-elaboration verified, strictly disjoint from `P2-Collect`, Stage 0, and all protected splits.
- **Primary endpoint (Teacher-Removed First-Choice Continuation Solve Rate):** Freeze each student. Propose ONLY its **greedy (`rank 0`) first tactic** before any reranking or Lean feedback (illegal/rejected first tactics count immediately as failures). If executable and open, pass the resulting Lean state to ONE **common frozen continuation policy (`m1_b1_muon_s1`)** with fixed allowance `B_cont = 16` Lean calls (`k = 4`, fixed seed `2027`). Count cold-verified full-file proofs only.
- **Secondary endpoints:** (i) One-shot greedy full solves, (ii) first-action Lean applicability rate, (iii) full student end-to-end search solves (`B = 32` Lean calls, `k = 8`, seed `7331`), and (iv) collection cost per repeatable reversal.
- **Analysis & verdict rule:** Pool both training seeds (`512 × 2 = 1,024` paired trials). Primary contrasts: `EI-Reversal − EI-Uniform` and `EI-Reversal − EI-DiffMatched`. Report `Δ pp`, discordant pairs (`gained / lost`), exact two-sided McNemar `p`, and **95% family-clustered bootstrap CI** (`10,000` replicates preserving paired arms), with Holm-Bonferroni correction across the 2 primary contrasts (`α = 0.05`).
  - **Minimum meaningful lift:** **`+2.0 pp`**.
  - **Supported:** `EI-Reversal` beats BOTH `EI-Uniform` and `EI-DiffMatched` with `Δ ≥ +2.0 pp` and 95% CI lower bound `> 0` (Holm-adjusted `p < 0.05`).
  - **Not Supported:** Both 95% CIs lie strictly below `+2.0 pp` (or point estimates `≤ 0` with upper bounds `< +2.0 pp`).
  - **Inconclusive:** Either 95% CI spans both `0` and `+2.0 pp`.

---

## 3. Pillar 1 — Cross-Step Memory $m_t$ vs Explicit-History Control (`~15–22 GPU-h`, Run Second)

### 3.1 Question & Cold-Replayed Multistep Dataset
On cold-verified `≥ 4`-action proofs, does carrying a learned `128-d` GRU cross-step memory $m_t$ updated on verified Lean transitions beat stateless, root-only, and **cheap explicit-history** controls at equal end-to-end wall time per theorem?

- **Cold-replayed transition extraction:** Replay eligible `v0.6.1` trajectories through Lean `4.37.0-rc2` + driver v2 (`e7ca8fc10b8d3295`) and record exact verified transitions `(s_t, a_t, f_t, s_{t+1})` from REPL outputs (never unverified raw ATOM concatenation!). Discard unverified or non-replaying trajectories.
- **Splits (`0` family overlap with each other, Pillar 2, Stage 0, or protected panels):**
  - `P1-Train`: `≥ 4,000` cold-verified independent families (`≥ 2,500` in `≥ 4` actions + `≥ 1,500` in `2–3` actions).
  - `P1-Dev`: `256` independent cold-verified `≥ 4`-action families (monitoring / timing calibration only).
  - `P1-Test`: **`512`** independent cold-verified families: **`384` in `≥ 4` actions (primary multistep stratum)** + `128` in `2–3` actions (all-goal reporting).

### 3.2 Arms (`~5M` D4 Dense Backbone, `2` Training Seeds: `s1 = 11`, `s2 = 22`)
Shared decoder backbone across all arms (`ConditionedCharDecoder`: `d = 256`, `L = 4`, `h = 8`, `ffn = 1024`, tied emb/head, `goal_max = 1200`, `tac_max = 192`; `~5M` params), trained with identical trajectory sampling, AdamW (`lr = 3e-4`, `500` warmup, cosine decay to `3e-5`, `wd = 0.01`, `clip = 1.0`, `bf16`), identical supervised tactic+EOS character budget, and identical update count:

| Arm | Policy input / conditioning | Purpose |
|---|---|---|
| `P1-Plain` | Current state $x_t$ only (`mode="state_only"`) | Stateless baseline |
| `P1-Root` | Root + current state (`mode="root_plus_state"`, `goal_max=1200`) | Root-context control |
| `P1-History` | **Mandatory cheap explicit-history control:** `root + current state + last 4 accepted (tactic, goal_delta, focus)` (`mode="explicit_history"`, `goal_max=1200`, target-preserving) | Cheap explicit-history baseline |
| `P1-GRU` | Current state $x_t$ + **`128-d` GRU cross-step memory $m_t$** (`CrossStepMemory`, tested **without static $z$**, zero-init conditioning projection, immutable per-node branch memory) | Dynamic learned cross-step memory |

*Conditional extension (I3 `Persistent` vs `Local` $K = 8$ discrete mixture):* Run ONLY if all 4 core arms and causal interventions complete before **11 Jan 2027** with `≥ 6 GPU-h` headroom remaining; otherwise defer and mark explicitly unrun.

### 3.3 Search Fairness, Causal Mechanism Checks, and Decision Rules
- **Frozen search harness:** Identical `state_only` duplicate-pruning rule, identical best-first priority (`cum_logprob`, re-expansion penalty `+2.0`), `k = 8` samples/expansion (`temp = 1.0`), deterministic per-theorem seed `crc32(f"{seed}|{id}")`, cold full-file verification required.
- **Primary fairness budget:** **Equal end-to-end active search wall time (`T_wall = 20.0 s` per theorem**, excluding one-time Lean file elaboration startup, charging all routing/memory/history formatting, policy inference, sampling, Lean REPL calls, and navigation) measured on dedicated non-contended slots.
- **Secondary diagnostic:** Equal-expansion budget (`B = 32` Lean calls), plus full latency/cost breakdown (policy ms, memory/history ms, Lean ms, duplicate pruning, VRAM, infra faults).
- **Mandatory causal interventions on `P1-GRU`** (run on `P1-Test` `≥ 4` stratum whenever `P1-GRU > P1-Plain`): (i) **reset** `m_t -> m_0` after step 1, (ii) **freeze** `m_t = m_0` throughout search, and (iii) **exchange** `m_t` across matched-depth prefixes of unrelated problems. A genuine memory claim requires the gain over `P1-Plain` to collapse under reset/freeze/exchange.
- **Analysis & verdict rule:** Primary endpoint = cold-verified solve rate on the **`≥ 4`-action stratum (`384 × 2 = 768` paired trials)** at equal wall time (`T_wall = 20.0 s`); also report all `512 × 2 = 1,024` goals. Three primary contrasts (`P1-GRU − P1-Plain`, `P1-History − P1-Plain`, `P1-GRU − P1-History`) with 95% family-clustered bootstrap CIs (`10,000` replicates) and Holm-Bonferroni exact McNemar (`α = 0.05`).
  - **Minimum meaningful lift:** **`+2.5 pp`**.
  - **Simplicity / adoption rule (charter §2):** Promote `P1-GRU` ONLY if it clears `+2.5 pp` over `P1-Plain`, beats `P1-History` with 95% CI lower bound `> 0`, AND passes the reset/freeze/exchange causal checks. If `P1-History` matches or exceeds `P1-GRU` (or `P1-GRU − P1-History` 95% CI includes `0`), **prefer explicit history** over learned GRU memory.

---

## 4. Schedule, Stop Criteria, and Archival

| Window (CET) | Milestone | Budget |
|---|---|---:|
| 1–3 Jan | Freeze preregistration; Pillar 2 (`P2-Collect` `3,600` roots → `2`-seed matched-budget replay → `P2-Test` `512` unseen eval); report Pillar 2 to Eigen | `~5–8 GPU-h` |
| 4–12 Jan | Pillar 1 (cold-replayed `≥ 4`-action corpus → `2`-seed `5M` D4 training across 4 arms → equal-wall-time `P1-Test` eval + causal interventions; conditional I3 if headroom) | `~15–22 GPU-h` |
| 13–14 Jan | Write final aggregate Stage 1 report (`reports/science_v2/programme_i/stage1_report.md`), push to `origin/programme-i-haken`, archive private artifacts to `gdrive:lvr-private/programme-i-stage1/` | `~0.5 GPU-h` |

**Hard stop criteria:** Stop any training run immediately on NaN/Inf or sustained loss divergence; stop Pillar 2 if `< 100` repeatable-reversal roots in `P2-Collect`; stop all GPU work by 14 Jan 18:00 CET to guarantee verified Drive archival before `swart` closes on **15 Jan 2027**.
