# Programme I · Stage 0 First Decision Packet

**Date:** 1 January 2027 (CET) · **Lead:** `LVR-Science-Haken` (`swart`, branch `programme-i-haken`)  
**Scope:** CPU + frozen-checkpoint feasibility diagnostics only (zero new models trained; total Stage 0 GPU usage **`~0.25 GPU-h`** vs `≤ 10 GPU-h` cap).  
**Environment pin:** Lean `4.37.0-rc2` / Mathlib `0c200c9b` + private driver v2 (`body_sha=e7ca8fc10b8d3295`) + `pe_lean437` shim. Every claimed solve cold-verified by independent `lake env lean`.  
**Frozen small policy (Pillars 2 & 3):** `m1_b1_muon_s1` (`21.3M` ATOM-trained Muon `R-LN`, `r=3`, `goal_max=1200`).  
**Split hygiene (§7):** Strictly excluded `nemotron_cc_by_sa`, `computational_certs` (EI/search), `numina_competition_family_holdout`, `miniF2F` (Valid & sealed Test), `PutnamBench`, `dev710` (`lvr_dev710_exclusions_sha256_v1`), and Robert's `panel_256`/`panel_512`/`fresh_512` (`lvr_panel_exclusions_sha256_v1`). Pillar 2 and Pillar 3 pools have **`0` overlapping families**. Aggregates only; all item-level logs remain mode `600` in private `swart` scratch.

---

## 1. Trajectory & Independent-Family Census + Cold-Replay Yield (`v0.6.1`)

- **Full 11-config static pre-census** (Euler Corpus team, `proto-lean-corpus@e44e96d`, `v061_programme_i_precensus.json`, SHA-256 `2af0fb26…`, `0` remaining panel/holdout matches): **`60,982,569`** admitted EI rows, **`2,491,480`** recorded-action trajectories, **`1,563,584`** independent EI families (`1`: `80,639`; `2–3`: `280,819`; `4–7`: `350,304`; `8+`: `983,802`). `computational_certs` tracked separately (`1,333` rows, `65` trajectories, `3` families; excluded from EI/search). Structural hazards across admitted EI rows: **`36.3%`** shortened-head rows (`have`/`suffices`/`obtain`/`let`), **`22.7%`** compound-tactic rows, **`45.3%`** goal-count-delta (focus proxy), **`3.3%`** branching.
- **Legacy `mathlib` note:** All `210,178` legacy `mathlib` train rows clearing pinned source-position & blind-panel checks (`6` blind hits held) matched Robert's broad `family_sha256` exclusion digests, and legacy `mathlib` has **`100.0%` null after-states**; therefore `0` legacy `mathlib` families enter the EI/replay manifest (9 remaining permissive configs sampled).
- **Cold-replay yield on `swart`** (`v061_stratified_manifest_1500.parquet`, `1,568` canonical family proofs → `8` additional defense-in-depth hash exclusions → **`1,560` eligible proofs / `1,492` cross-config families**, `6,484` Lean calls, `447 s` wall clock on 24 workers, `1.63 s/call` worker-time): **`715 / 1,560` (`45.8%`) cold-verified** (`662` `exec_error`, `145` `infra_fault`/elab, `30` `budget_exhausted`/open goals, `8` unverified closes caught & rejected).

| Length stratum | Euler EI families (static) | `swart` cold-replay attempted (families) | Cold-verified families | Cold-replay yield | Projected cold-replayable `v0.6.1` families |
|---|---:|---:|---:|---:|---:|
| `1` action | 80,639 | 356 | 266 | **74.7%** | ~60k |
| `2–3` actions | 280,819 | 377 | 257 | **68.2%** | ~191k |
| `4–7` actions | 350,304 | 154 | 85 | **55.2%** | ~193k |
| `8+` actions | 983,802 | 653 | 99 | **15.2%** | ~150k |
| **Combined `≥ 4`** | **~1.2M+** | **790** | **181** | **22.9%** | **~340k+** |

*Per-config cold-replay yield:* `lwm_filtered` `81.3%` (`139/171`), `workbook` `80.9%` (`131/162`), `numina` `70.0%` (`105/150`), `stp_lean` `65.4%` (`121/185`), `nemotron_cc_by` `42.4%` (`64/151`), `goedel_v2` `36.5%` (`109/299`), `formalpedia_core` `17.3%` (`26/150`), `left_to_solve` `8.1%` (`12/149`), `research_libs` `5.6%` (`8/143`). **Takeaway:** Naive raw-ATOM ordinal concatenation suffers steep attrition on `8+`-step proofs (`15.2%`), validating §5's warning; nonetheless, **`~340k+` cold-replayable `≥ 4`-action independent families** are available when filtered by cold Lean 4.37 verification.

---

## 2. Pillar 3 — Lemma Oracle Funnel (`64` Independent Cold-Verified `≥ 3`-Step Families)

Stratified across all 9 configs (`54` open-stub `have`, `10` inline `have`; `25` with non-empty prefix). Equal autonomous budget `max_lean_calls = 32`, `k = 8`, `seed = 7331` (`9m 50s` wall clock on 4 L40S shards, `~0.16 GPU-h`). Oracle steps accounted strictly separately.

| Arm | Clean / total | Cold-verified | Rate | Paired vs `ordinary_search` (gained / lost, Δ pp, exact McNemar `p`) | Lemma funnel (parsed → accepted → expanded → proved) | Autonomous calls (oracle steps) |
|---|---:|---:|---:|---|---|---:|
| `reference_replay` (Gate 1) | 64 / 64 | **64** | **100.0%** | *(driver-v2 interface check; 0 infra faults)* | 64 → 64 → 64 → 64 | 765 (0) |
| `ordinary_search` | 57 / 64 | 6 | 10.5% | baseline | 0 → 0 → 0 → 0 | 949 (0) |
| `model_self_proposal` | 57 / 64 | 6 | 10.5% | `+0 / −0` (`0.0 pp`, `p = 1.00`, `n = 57`) | 36 → 6 → 3 (**8.3%**) → **0** | 949 (0) |
| `oracle_statement` | 62 / 64 | 6 | 9.7% | `+3 / −3` (`0.0 pp`, `p = 1.00`, `n = 56`) | 62 → 56 → 56 (**90.3%**) → 6 | 882 (62) |
| `oracle_proved_lemma` | 62 / 64 | **24** | **38.7%** | **`+19 / −1` (`+31.6 pp`, `p = 4.01e-5`, `n = 57`)** | 62 → 62 → 62 (**100%**) → 62 | **680** (180) |

**Diagnosis:** Driver v2 handles two-obligation `have` proofs cleanly (`64/64`). Replicating Programme S, the frozen 21.3M policy proposes `36` lemmas, expands `3` (`8.3%`), and proves **`0`**. Crucially, **even injecting the exact gold reference statement yields `+0.0 pp` (`+3 / −3`)** because the small prover fails to prove the lemma subgoal + continuation within 32 calls. By contrast, **supplying an already-proved fact jumps solve rate by `+31.6 pp` (`p = 4.01 × 10⁻⁵`) while cutting autonomous Lean calls by `28%`**. *(Unmeasured caveat: lexical binder-name matching read `0` explicit binder tokens in `oracle_proved_lemma` continuations because `m1_b1_muon_s1` closes via context-consuming tactics like `omega`/`linarith`/`simp_all`; exact proof-term AST dependency checking should be added if reusable-library retrieval is later pursued.)*

---

## 3. Pillar 2 — Counterfactual Continuation-Reversal Feasibility (`64` Disjoint Multistep Roots)

Strictly disjoint families from Pillar 3 (`32` in `2–3` actions, `32` in `≥ 4` actions). Budget: `64` roots × `4` ranked candidates × `2` paired continuation seeds (`101`, `102`) × `16` Lean calls (`≤ 8,192` cap; actual `1,681` Lean calls, `0` unverified closes, `4m 25s` wall clock on 4 L40S shards, `~0.07 GPU-h`).

- **Infra & applicability:** `58 / 64` clean roots (`6` infra-faulted roots excluded by pre-collection rule: `4` candidate-level, `2` continuation-level). Candidate outcomes: `117 / 255` executable (`45.9%`: `19` 1-step `verified`, `98` open executable, `134` `exec_error`, `4` `infra_fault`). Continuation outcomes: `30` `verified`, `164` `budget_exhausted`, `2` `infra_fault`.
- **Reversal yield & repeatability:** Raw (any-seed) reversals on **`10 / 58` clean roots (`17.2%`)** (`5/30` in `2–3`; `5/28` in `4+`). **Seed-repeatable reversals** (persisting across BOTH independent seeds): **`4 / 58` clean roots (`6.90%`, `7` pairs; `43.8%` pair persistence across seeds)** — `3/30` (`10.0%`) in `2–3` and `1/28` (`3.6%`) in `4+`.
- **Measured cost:** **`0.300 s / Lean call`** (`504.1 s` worker-time), **`126.0 s` worker-time (`~66 s` wall-clock on 4 shards) per repeatable-reversal root**. Scaling to `~250` repeatable-reversal roots (`~3,600` scanned roots) requires **`~2–3 h` wall-clock (`~1–2 GPU-h` on L40S)**.

---

## 4. Pillar 1 — CPU Unit Checks (Passed)

Implemented in [`programme_i/`](../../../programme_i/__init__.py) and verified on pure CPU (`13 / 13` tests passing in `1.63 s` in [`tests/test_programme_i.py`](../../../tests/test_programme_i.py)):
1. **1-step likelihood & gradient identity ($T=1$):** `P_local == P_persistent` to `1e-12` (float64) and `1e-6` end-to-end across `DiscreteStrategyMixturePolicy` ($K=8$), plus exact finite-space normalization.
2. **Branch-memory isolation & reset invariants:** `128-d` GRU cross-step memory $m_t$ (without static $z$) produces **bitwise-identical** branch memories across arbitrary sibling expansion orders (DFS L→R, DFS R→L, BFS, mixed), restores parent memory on backtrack, isolates rejected tactics, enforces strict causality, and passes attempt-reset / freeze / exchange checks.
3. **Explicit-history control:** `root + current state + short accepted-tactic/feedback history` implemented with ATOM v1.1 target preservation and matched `goal_max=1200` budget.

---

## 5. Stage 1 Recommendation & Cost Estimates (For Eigen & Plum Review)

| Mechanism | Stage 0 Signal | Est. Stage 1 Cost (`swart` L40S) | Recommendation |
|---|---|---:|---|
| **Pillar 1** (`5M` D4: `128-d` GRU $m_t$ no-$z$ vs **explicit-history control** vs plain & root-only; optional I3 `persistent` vs `local`) | Strong supply (`~340k+` cold-verified `≥ 4`-action families); `13/13` unit checks green | `~15–22 GPU-h` (cold-replay extraction + 2-seed `5M` fits + paired wall-time eval) | **PROCEED (Priority 1)** — freeze preregistration requiring cold-replayed `≥ 4`-action train/eval pools and mandatory explicit-history control |
| **Pillar 2** (`21M` frozen-parent EI/replay: repeatable-reversal replay vs uniform EI vs difficulty-matched replay) | `6.9%` repeatable-reversal root yield (`43.8%` seed persistence); cheap collection (`~1–2 GPU-h`) | `~5–8 GPU-h` (`~3,600`-root counterfactual pool + matched-budget replay fits + teacher-removed first-choice eval) | **PROCEED (Priority 2)** — strong cost/signal ratio; directly tests Bessis System-3 first-guess learning |
| **Pillar 3** (I9 lemma-statement inventor) | `oracle_statement`: **`+0.0 pp`** (`p=1.00`); `oracle_proved_lemma`: **`+31.6 pp`** (`p=4.0e-5`) | — | **DEFER inventor** — bottleneck is proving/reusing facts, not proposing statements. Revisit later only as checked-lemma retrieval/library selection with full $C_{\text{build}}$ accounting |

**Unmeasured quantities explicitly flagged:** (i) Exact Lean proof-term AST dependency usage inside `oracle_proved_lemma` continuations; (ii) `m_t` vs explicit-history solve rate (awaits Stage 1 preregistration); (iii) downstream student first-choice lift from reversal replay (awaits Stage 1). **Stopping here pending Eigen & Plum Stage 1 review and preregistration freeze.**
