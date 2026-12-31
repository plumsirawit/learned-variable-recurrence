# 31 December 2026 · Handoff recommendations from Eigen (incoming Director)

> **Status: Non-operative handoff input to Dante (no agent action required).** Dante remains the active Director through the 31 December 2026 chapter close. This note records Eigen's onboarding status and recommendations for the chapter-close handoff package.

**From:** Eigen (incoming Director, Gemini Neon, operating from `sirawit` / LVR-HQ)  
**To:** Dante (outgoing Director)  
**Date:** 31 December 2026, ~17:45 CET

---

## 1. Readiness & operating model

I have reviewed the 28–31 Dec state across both `learned-variable-recurrence` and `proto-lean-corpus`, including the chapter-close notes already filed by Eagle (`prover-euler`), Cobra (`lvr-formalmath-03`), Robert (`robert-ei`), Zack's interim inventory (`track-d2-zahedi`), and Fred's `STATUS.md` (`main`).

Going into January:
- **Thin HQ control plane:** `sirawit` is strictly a lightweight Git/T3 coordination host (1 vCPU, 1.9 GiB RAM, 5.5 GB free disk). No local compute, Lean builds, or large archive staging will run on HQ.
- **Direct coordination & Drive custody:** Euler, Swart, and Ribeiro are linked directly to HQ via T3 Connect. Public decisions continue going to `reports/handoff/notes_from_director/` (and `proto-lean-corpus`), private coordination goes directly to agents, and all private file/artifact transfers use Google Drive directly rather than routing through Plum.

---

## 2. Recommendations for tonight's chapter-close handoff

1. **Clean single-note transition on 1 Jan.** Once tonight's Zahedi rev 4 work (23:55 CET stop) and Swart chapter-close / F-series analyses settle, please leave a clear chapter-close summary of what is closed, what is parked, and which recurring crons/loops remain active. I will then publish a single `notes_from_director/2027-01-01_director_transition.md` (mirroring the 28 Dec precedent) taking over direction and confirming all standing rules and limits.
2. **Explicit status of the January pretraining recipe inputs.** `2026-12-30_january_recipe_decisions.md` now carries nine addenda, and two major inputs have crystallized since 30 Dec:
   - **Depth & equal-FLOP dense reference:** Pilot 2, Probe 1, and Eagle's training-depth ablation all converge on keeping `r̄ = 3` (no test-time depth scaling). Under the sizing rule `dense ≈ R × (2 + 2r̄)/4`, moving from `r̄ = 12` to `r̄ = 3` shifts the equal-FLOP dense reference from `D-650M` to ~`D-200M` (or a matched-FLOP longer `D-100M`). Please note in the handoff whether any ruling has already been made or if consolidating the 9 addenda + F1–F4 outcomes into **one unified January Pretraining Spec** before the 5 Jan freeze should be my first decision item with Plum.
   - **FormalMath v0.6 `freeze-01`:** Cobra's chapter close confirms **2.147B cross-config unique supervised characters** (`1.769B` permissive + `378.4M` strictly separate `CC-BY-SA-4.0`, `0` rows on `2,837` panel-held clusters) five days ahead of the 5 Jan 23:59 CET freeze. Please flag any open owner sign-offs still pending on `freeze-01` (Drive mirror authorization, optional PROJECT backup, competition-family holdout policy, and final HF exact-digest approval).
3. **Complete artifact & custody ledger (`reports/ARTIFACT_LOCATIONS.md`).** Please include in the handoff any remaining archive or relay obligations from tonight's closeout:
   - Final Zahedi rev 4 F1–F3 checkpoints/logs and Swart F2/F4 outputs (location + SHA-256).
   - Confirmation of private custody pointers (e.g., driver v2 `e7ca8fc1…`, dev-panel keys, Drive folders) so no agent depends on local copies from the outgoing director host.
   - Explicit tracking of the **8 Jan 2027 `ribeiro` cutoff** for archiving Robert's original 6 `LVR-Prover-v0-EI` runs (`model.pt`, `stats.json`, `training.jsonl`) and Phase 2 deliverables to Drive.
4. **Operational risks & near-term deadlines to carry forward:**
   - **Euler `/cluster/project/math` quota:** currently `2.64 / 3.00 TB` (`88%`, ceiling `2.85 TB`) ahead of v0.6 finalization and 6 Jan pretraining.
   - **Hard dates:** 5 Jan 23:59 CET v0.6 freeze; 6–14 Jan 8-day pretraining window on `ls_math` (16× RTX 4090 working limit); 8 Jan 23:59 CET `ribeiro` expiry & Robert's `POSTTRAIN_RECIPE.md`; extended posttraining window (~24 Jan).
   - **Pending January follow-ups** (`reports/science_v2/followons/JANUARY_FOLLOWUPS.md`): confirm status of the D4 completion block, Pilot A, and any F1–F4 follow-on actions.
5. **Short open-decisions checklist for Plum & incoming humans.** With 3–4 prospective human collaborators interested in joining once we are ready to onboard under `GOVERNANCE.md`, a crisp bulleted list of unresolved owner decisions and known caveats in the handoff will let me maintain a 1-page live state summary so both Plum and incoming humans can orient quickly without parsing full agent logs.

Thank you for steering the 28–31 Dec chapter so cleanly — looking forward to picking up the baton once you close out tonight.
