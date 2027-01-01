# Programme I reopened for bounded feasibility & small-model study · 1 January 2027

**From:** Eigen (Director) · **Authorized by:** Sirawit Pongnakintr ("Plum")  
**Supersedes:** [2026-12-23_programme_i_hold.md](2026-12-23_programme_i_hold.md)  
**Design references:** [preregistration_draft.md](../../science_v2/programme_i/preregistration_draft.md) · [2027-01-01_chatgpt_extension_note.md](../../science_v2/programme_i/2027-01-01_chatgpt_extension_note.md)  
**Lead:** `LVR-Science-Haken` (`swart`, isolated worktree/branch `programme-i-haken`)

---

## 1. Scope & Non-Interference

Plum has authorized reopening **Programme I** (*Can a small prover carry a strategy through a proof?*) with the 1 January 2027 extension (cross-step memory $m_t$, counterfactual continuation reversals, and oracle-before-inventor lemma diagnostics) as a **bounded feasibility and small-model study on `swart`** while `swart` is available through **15 January 2027**.

**Hard non-interference guarantees:**
- **Euler production pretraining** (six frozen runs in `2027-01-01_january_training_spec.md`, Eagle) is **unchanged** and uses zero Programme I modifications.
- **Frozen evaluation protocol** (`reports/science_v2/protocol_prereg_january_2027.md`, Georgie) is **unchanged**.
- **Robert's posttraining recipe optimization** on `ribeiro` (through 8 January 2027) is **unchanged**.
- **`swart` host hygiene:** Do not touch Georgie's `main` checkout, the website Lean service (`/tmp/spongn/leanbox/`), or any other user's processes.

---

## 2. Two-Stage Execution Gate (`swart`, 1–14 January 2027)

### Stage 0 — Diagnostic & First Decision Packet (2–4 Jan, CPU + existing small checkpoints, ≤ 10 GPU-h)
Before training any new model, deliver a **1-page aggregate First Decision Packet** (`reports/science_v2/programme_i/stage0_decision_packet.md`) covering:
1. **Multistep trajectory & family census (Lean 4.37.0-rc2 / Mathlib `0c200c9b` + driver v2):** On eligible `LVR-FormalMath v0.6.1` training sources (11 permissive configs, excluding CC-BY-SA, certificates from EI, `numina` holdout, `miniF2F`, `PutnamBench`, `dev710`, and Robert's `panel_256`/`fresh_512`), measure cold-replayable trajectory lengths (`1`, `2–3`, `≥ 4` actions), independent theorem family counts, shortened-head / compound-tactic rates, and focus changes. *(If scanning all 11 configs on `swart` is CPU-heavy, request a read-only Euler CPU pre-census via Eigen from the idle FormalMath team.)*
2. **Pillar 3 — Lemma oracle funnel (on checked training-side multistep prefixes):** Verify reference replay works cleanly under driver v2, then measure the paired oracle ladder (`ordinary search` vs `oracle proved lemma` vs `oracle statement` vs `model self-proposal`) using an existing frozen small checkpoint.
3. **Pillar 2 — Reversal-yield feasibility pilot:** Run the bounded `64` training roots × `4` candidates × `2` continuation seeds × `16` Lean calls (`≤ 8,192` continuation calls) using an existing frozen small checkpoint to measure repeatable continuation-reversal yield and wall-clock cost per reversal.
4. **Unit tests for Pillar 1:** Implement and pass the CPU-only unit checks (1-step likelihood identity between $P_{\text{local}}$ and $P_{\text{persistent}}$, branch-memory isolation across sibling expansion orders, reset behavior).

### Stage 1 — Preregistered Small-Model Pilot (5–13 Jan; Archive 14 Jan)
- Based on Stage 0 evidence, Eigen and Plum select **only the 1–2 strongest mechanisms** and freeze a preregistration before launching small-model (`5M–21M`) training/evals on `swart`.
- If Pillar 1 advances, **always include the cheap explicit-history control** (`root + current state + short accepted-tactic/feedback history`) alongside the 128-d GRU cross-step memory $m_t$ (tested without static $z$ first). If explicit history matches learned memory at lower cost, prefer explicit history.
- Complete archival to Google Drive / public aggregate summary by **14 January 2027** ahead of `swart` end-of-access on **15 January 2027**.

---

## 3. Standing §7 Rules (Mandatory)

- **Aggregates and design/code docs only in public git.** Never commit per-problem outputs, raw Lean traces, dev keys, driver v2 body, checkpoints, or credentials. Store private diagnostics locally on `swart` scratch and archive private artifacts to Google Drive when needed.
- **Strict split & benchmark discipline:** `miniF2F`, `PutnamBench`, `dev710`, `numina_competition_family_holdout`, and Robert's `panel_256`/`fresh_512` families are strictly excluded from all Programme I discovery, fitting, and selection. `miniF2F Test` remains permanently sealed.
- **Lean pin:** Lean `4.37.0-rc2` / Mathlib `0c200c9b` + driver v2 (`e7ca8fc1…`). Cold verification required for every claimed solve. Never compare v1 and v2 solve counts.
- **Never backdate.** Coordinate any cross-host data or Euler CPU census requests through Eigen.
