# Programme I · Stage 1 Pillar 2 Report (Counterfactual Continuation-Reversal Replay)

**Date:** 2 January 2027 (CET) · **Lead:** `LVR-Science-Haken` (`swart`, branch `programme-i-haken`)  
**Preregistration:** [stage1_preregistration.md](stage1_preregistration.md) (`bce78eb6`, frozen before collection/training)  
**Environment pin:** Lean `4.37.0-rc2` / Mathlib `0c200c9b` + private driver v2 (`body_sha=e7ca8fc10b8d3295`) + `pe_lean437` shim. Only independent cold full-file `lake env lean` proofs count.  
**Parent policy:** Frozen `m1_b1_muon_s1` (`21.3M` ATOM-trained Muon `R-LN`, `r = 3`, `goal_max = 1200`).  
**Total Pillar 2 GPU usage:** **`~2.75 GPU-h`** (`1.16` collect + `0.06` train + `1.52` unseen eval; well below the `5–8 GPU-h` cap).

---

## 1. Verdict

**Preregistered joint verdict: `INCONCLUSIVE` (strong per-example reversal signal, modest margin vs 11.8× larger uniform EI).**

- **`EI-Reversal` decisively beats `EI-DiffMatched`** (identical `141`-pair pool size, `29.1` epochs, matched on config, length stratum, executable candidate count, and parent log-prob quartile): **`+2.41 pp`** on the primary teacher-removed first-choice endpoint (`95% CI [+0.90, +4.01]`, exact McNemar `p = 1.82e-4`, Holm `p = 3.64e-4`) and **`+2.88 pp`** on end-to-end search (`95% CI [+0.93, +4.86]`, `p = 6.17e-4`).
- **`EI-Reversal` edges out `EI-Uniform`** (which had `1,663` unique winners — **`11.8×` more unique data**) by **`+1.01 pp`** on first-choice (`95% CI [−0.40, +2.51]`, Holm `p = 0.154`) and **`+0.62 pp`** on end-to-end search (`95% CI [−1.24, +2.48]`, `p = 0.532`). Because the `EI-Reversal − EI-Uniform` 95% CI spans both `0` and the `+2.0 pp` threshold, the preregistered joint adoption rule resolves to **`INCONCLUSIVE`**.

---

## 2. Immutable Counterfactual Pool (`P2-Collect`) & Matched-Budget Fits

Sampled from `LVR-FormalMath-v0.6.1@2279ca4d92dd` (`6` permissive non-cert configs) with verified **`0` family overlap** against `P2-Test`, `P1-Reserved`, Stage 0, `dev710`, Robert's panels, `numina` holdout, CC-BY-SA, certs, `miniF2F`, and `PutnamBench`.

- **Collection (`3,600` roots × `4` ranked candidates × `2` seeds × `16` Lean calls, `1h 9m 47s` on 12 shards):**
  - Clean roots: **`3,156 / 3,600`** (`444` infra-excluded by pre-collection rule; `75,324` Lean calls at `0.340 s/call`; `10` unverified closes rejected by cold verification).
  - Candidate applicability: `5,749 / 14,231` (`40.4%`: `992` 1-step `verified`, `4,750` open, `8,097` `exec_error`, `1` `parse_error`, `7` `unverified_close`, `384` `infra_fault`). Continuation outcomes: `1,218` `verified`, `8,125` `budget_exhausted`, `3` `unverified_close`, `154` `infra_fault`.
  - Raw any-seed reversals: **`286 / 3,156` (`9.06%`)**. **Seed-repeatable reversals (BOTH seeds `101` & `102`):** **`125 / 3,156` (`3.96%`, `176` pairs, `36.6%` pair persistence)** — cleared the preregistered `≥ 100`-root gate (`204.7 s` worker-time / `33.5 s` wall-clock on 12 shards per repeatable-reversal root).
- **Matched-budget replay training (`256` updates, batch `64` = `16` pool + `48` disjoint `v0.6.1` ATOM replay, fresh AdamW `lr = 1e-5`, 2 seeds `s11`/`s22`, `3m 41s` total, `0` NaN/Inf):**
  - `EI-Reversal`: `141` unique winning pairs (`29.05` effective epochs, `359k` sup chars).
  - `EI-DiffMatched`: `141` disjoint non-reversal winning pairs (`136/141 = 96.5%` exact 4-way match, `5/141` 3-way match, `0` unmatched; `29.05` effective epochs, `364k` sup chars).
  - `EI-Uniform`: `1,663` unique cold-verified winning pairs (`2.46` effective epochs, `358k` sup chars).
  - `R0`: `0/64` pool + `64/64` disjoint `v0.6.1` ATOM replay (`419k` sup chars).

---

## 3. Unseen-Family Evaluation (`P2-Test`: `512` Disjoint Multistep Families × 2 Seeds)

| Arm | First-action applicable | One-shot verified | **Primary: First-choice verified** (`2–3` / `4+`) | Per-seed (`s11` / `s22`) | Secondary: E2E search (`B = 32`) |
|---|---:|---:|---:|---:|---:|
| **`P0`** (unchanged parent) | 32.54% | 6.79% | **8.58%** (`13.2%` / `4.0%`) | 8.58% / 8.58% | **26.35%** (`254/964`) |
| **`R0`** (pure `ATOM` replay) | 52.10% | 8.20% | **12.20%** (`19.0%` / `5.4%`) | 12.40% / 12.00% | **31.88%** (`315/988`) |
| **`EI-DiffMatched`** (`141` pairs) | 53.30% | 9.20% | **14.40%** (`22.7%` / `6.2%`) | 13.60% / 15.20% | **34.62%** (`341/985`) |
| **`EI-Uniform`** (`1,663` pairs) | **54.32%** | 10.94% | **15.86%** (`24.6%` / `7.2%`) | 15.46% / 16.27% | **36.91%** (`361/978`) |
| **`EI-Reversal`** (`141` pairs) | 52.75% | **11.91%** | **17.02%** (`27.0%` / `7.0%`) | **16.20% / 17.84%** | **37.49%** (`367/979`) |

### Paired Contrasts (`10,000` Family-Clustered Bootstrap Replicates, Exact Two-Sided McNemar)

| Contrast | Endpoint | Paired `n` (`fams`) | Gained / Lost | Δ pp | 95% Family Bootstrap CI | Exact McNemar `p` | Holm `p` |
|---|---|---:|---:|---:|---|---:|---:|
| **`EI-Reversal − EI-DiffMatched`** *(primary)* | First-choice | 997 (499) | `+32 / −8` | **`+2.41`** | **`[+0.90, +4.01]`** | `1.82e-4` | **`3.64e-4`** |
| **`EI-Reversal − EI-Uniform`** *(primary)* | First-choice | 994 (498) | `+25 / −15` | **`+1.01`** | `[−0.40, +2.51]` | `0.154` | `0.154` |
| `EI-Reversal − R0` | First-choice | 997 (499) | `+53 / −5` | `+4.81` | `[+3.01, +6.73]` | `3.50e-11` | — |
| `EI-Reversal − P0` | First-choice | 999 (500) | `+94 / −10` | `+8.41` | `[+5.90, +11.11]` | `2.87e-18` | — |
| `EI-Uniform − R0` | First-choice | 996 (499) | `+43 / −5` | `+3.82` | `[+2.21, +5.54]` | `1.37e-8` | — |
| `EI-Reversal − EI-DiffMatched` | E2E (`B=32`) | 972 (496) | `+46 / −18` | **`+2.88`** | **`[+0.93, +4.86]`** | `6.17e-4` | — |
| `EI-Reversal − EI-Uniform` | E2E (`B=32`) | 966 (491) | `+35 / −29` | `+0.62` | `[−1.24, +2.48]` | `0.532` | — |
| `EI-Reversal − P0` | E2E (`B=32`) | 951 (481) | `+122 / −17` | `+11.04` | `[+7.98, +14.20]` | `9.10e-21` | — |

---

## 4. Scientific Takeaway & Actionable Input for January Posttraining (`POSTTRAIN_RECIPE.md`)

1. **Disagreement / reversal signal per example is real and transfers without a reranker:** With identical pool size (`141` pairs), repetition (`29.1×`), and difficulty matching, repeatable-reversal winners outperform non-reversal winners by **`+2.41 pp`** on teacher-removed first-choice (`p = 3.64e-4`) and **`+2.88 pp`** on end-to-end search (`p = 6.17e-4`), consistently across both training seeds (`+2.60 pp` on `s11`, `+2.64 pp` on `s22`), and achieve the highest one-shot solve rate (`11.91%`).
2. **Dedicated counterfactual collection does not pay for itself over ordinary EI:** Dedicated multi-candidate counterfactual probing (`~24` Lean calls/root, `1.16 GPU-h` for `125` reversal roots) only edged out `EI-Uniform` (`1,663` winners) by `+1.01 pp` (`CI [−0.40, +2.51]`).
3. **Zero-overhead recommendation for Robert's EI recipe:** Do **not** add a separate counterfactual collection pass. Instead, during ordinary `B = 32` best-first EI collection (which already explores multiple root siblings), **flag and up-weight in-tree reversals** (where a higher-logprob legal sibling failed to close while a lower-logprob sibling closed and cold-verified) — capturing the `+2.4 pp` per-example signal at **zero extra Lean cost**.
