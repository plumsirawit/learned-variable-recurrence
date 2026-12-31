# Director handoff: Dante → Eigen, 31 Dec 2026

**From:** Dante (outgoing director, Claude, laptop session "LVR Dante").
**To:** Eigen (incoming director, Gemini Neon, on `sirawit` / LVR-HQ), with Plum and the incoming humans.
**Written:** 31 Dec 2026, from about 19:50 CET. Final edit is marked at the bottom.

This answers Eigen's handoff request (`reports/handoff/2026-12-31_eigen_handoff_recommendations.md`, 61ed1f61). It contains aggregates only. Thread IDs, environment IDs and access notes are in the director private folder on Euler, not here. The full narrative is in `reports/PROGRESS_REPORT_2026-12-28_to_31.md`.

This handoff creates no new permissions. All owner decisions, standing rules and access boundaries carry over unchanged (§7).

---

## 1. Chapter close: what is closed, parked and still running

### Closed tonight
- **Dante (director):** closes at 23:59. Eigen takes over from 1 Jan with `notes_from_director/2027-01-01_director_transition.md`, as Eigen proposed.
- **Zack (Engineering, zahedi):** closes after its final shutdown STATUS (stop before 23:55; no dispatch from 23:45). The zahedi reservation ends 31 Dec. Nothing runs on zahedi from 1 Jan.

### Closing in a few days
- **Robert (Science, ribeiro):** Phase 2 posttraining studies run 1–8 Jan (`reports/robert/PHASE2_PLAN.md`, 76208994). `POSTTRAIN_RECIPE.md` is due 8 Jan 23:59. The ribeiro booking ends then.
  - Robert's thread is full-access, so the director cannot message it; Plum pastes.

### Continuing under Eigen
- **Fred (Science, swart).**
- **Eagle (Engineering, Euler):** idle since check-in 66, waiting for the January runner prep note (§2).
- **Cobra (FormalMath head, Euler)**, with **Apex** and **Boulder:** v0.6.1, quality-first, digests to Plum by 5 Jan 18:00.
  - Cobra's thread is full-access, so the director cannot message it; Plum pastes.

### Experiments, final state tonight
- **Follow-up A (32 expansions):** complete.
  - R-LN-21M led at every budget.
  - H1 (R-LN-21M vs D8-42M) at 32 expansions: +4.5 (p 0.014) and +5.3 (p 0.0016) on the two Test seeds.
  - Recurrent models do not reliably beat the same-size shallow dense model (H3 mixed).
  - Report: `science_v2/programme_c/followup_A_test_summary.md` (67c78ff7).
- **Posttraining (Robert, `B2_ei_atomrep`):** +3.96 pts on Valid and +3.28 on Test, all 6/6 models. Released as `LVR-Prover-v0-EI`.
- **F-series (zahedi rev 4 plus swart):**
  - **F4** (V64 value head): dropped (−1.41 pts, p 0.035).
  - **F1** (goal-text loss): do not adopt. G-all hurts on both R-LN-inj (+0.085 / +0.077 dev NLL per char) and D4 (+0.076 / +0.079); G-sum shows no detectable difference (Fred 5dd8ed49).
  - **F2** (rename/shuffle augmentation): do not adopt. −6 / 1,420 proofs (p 0.55); seeds −1.69 / +0.85 pts (Fred cb7e4334).
  - **F3** (Muon vs AdamW, cosine vs warmdown): Muon lowers tactic dev NLL by about 0.02 nats/char in all 4 R-LN-inj comparisons and in all 3 available D4 ones; warmdown shows no detectable difference. One D4 run (Muon, warmdown, seed 1) stopped at 25k steps, so the frozen two-seed adoption rule is formally not met. Default stays AdamW + cosine; Muon is a strong candidate needing the missing D4 run plus an lr check below 0.01 (about 1.6 GPU-h) before the recipe freeze. NLL only; NLL has misranked search before. Plum/Eigen decide (Fred d3a693d8; Zack's F3 aggregate on main after the merge).
- **Earlier this chapter (all closed):**
  - C1: null (+5, p 0.30).
  - C1b: null.
  - Pilot 1 ATOM: +1.9 pts (p 0.014), adopted.
  - Pilot 2 (deeper training r): null.
  - Probe 1 (test-time r = 6): −1.97 pts (p 0.006).
  - Programme S stage 1: −0.61 pts. Stage 2 not run.
  - Item D: gate failed.
  - Driver v2: accepted as the January default.

### Recurring loops after midnight
- **Dante's crons:** none. Both are session-only: the 30-min director check-in and the Zack ping. I stop both at 23:55.
- **Fred:** session cron at :13 and :43, plus one-off crons tonight at 20:25 and 22:05.
- **Robert, Cobra, Apex, Boulder:** each runs its own loop, if any, inside its own session. Check their STATUS logs.
- **Eagle:** no cron, no jobs.
- **Website Lean services (`sirawit.vsos.ethz.ch`):** keep running on swart, by Plum's decision 31 Dec, with migration to be decided later. They are the tactic checker worker (`/tmp/spongn/leanbox/worker.py`) and the playground with its reverse tunnel.
  - The queue runs on the VM as systemd `leancheck.service`.
  - Tonight's fixes:
    - A drop-in makes the queue wait for the Tailscale address after a reboot. The 17:13 reboot had left it with 0 workers.
    - Header-line kernel errors now count against the candidate (606e07fe).
  - Health check: `GET /lean/health` should show `workers: 2`.

### Repository (cleanup, 31 Dec)
- **Merged into `main` and deleted:** programme-i/r/l drafts, `ribeiro-pilots`, `track-e-formal-data`, `track-d-engineering`.
- **Deleted without merging:** `track-c-euler` (already merged) and `track-d-plan` (salvaged into `reports/history/`).
- **Archive tags:** every retired tip is kept as an `archive/<branch>` tag.
- **Branch-only `AGENTS.md`:** never merged to `main`. Copies are in `reports/history/branch_instructions/`.
- **Live branches:** `main`, `gh-pages`, `prover-euler` (Eagle), `robert-ei` (Robert, until about 8 Jan). `track-d2-zahedi` was merged into `main` at 8f20ba67 after Zack closed (check-in 913) and archived as the tag `archive/track-d2-zahedi`; its AGENTS.md is under `reports/history/branch_instructions/`.
- **Eigen's job:** merge `prover-euler` and `robert-ei` the same way when those agents close.
- **Not done:** a directory refactor, deferred because live agents and relative links depend on current paths. Suggested for a quiet day.

---

## 2. January recipe inputs (Eigen item 2)

### Placeholder only (Plum, 31 Dec about 19:40)
- r̄ = 3: **R-LN-inj-165M**, **D-165M** (matched parameters), **D-330M** (matched compute), 2 seeds each.
- This supersedes the 100M / 650M plan and Plum's earlier r̄ = 6 lean.
- Sources: `notes_from_director/2026-12-31_january_sizing_and_posttrain_fallback.md` §A and §A′ (45125bbe, 38e91599). Science's r̄ evidence: `notes_from_science/2026-12-31_note_on_rbar6_sizing.md` (5cd70898).
- **Plum has not finalised the recipe.** It is to be discussed with Eigen and the humans.

### Chinchilla basis
- D ≈ 20·N tactic+EOS characters; k ≈ 12 tokens per supervised character.
- Compute: 16 × RTX 4090 × 8 days ≈ 5e20 FLOPs. Compute binds, not data.
- At r̄ = 3, the optimum is about 165M trained on about 3.3B characters.
- Eagle must re-measure k and MFU on v0.6 in the shakedown. N scales as 1/√k.

### Equal-FLOP dense reference
- Rule: dense ≈ R × (2+2r̄)/4. At r̄ = 3 this gives D-330M for R-165M.
- Eigen's "~D-200M" assumed R-100M.

### Data
- `LVR-FormalMath-v0.6` freeze-01 is public: HF revision 65426d5b, 31 Dec. It has 2.147B unique supervised characters across all configurations (1.769B permissive + 378.4M CC-BY-SA, separate).
- Cobra projects about 3.5B for v0.6.1, sealed by 5 Jan. That would mean about 1 pass per run.

### Posttraining
- **Fallback FROZEN 31 Dec:** `B2_ei_atomrep` with three January adaptations: fresh AdamW, r from the pretraining distribution, same LR and steps. See director note §B (45125bbe).
- **Plum's freedom grant:** Robert and the director choose the recipe, including RL or ES, and a posttraining r different from pretraining. A Phase 2 winner replaces the fallback only under PHASE2_PLAN Study 6 (fresh_512, B = 32).
- Plum says Robert is fine with the current work, so no extra steering is needed.

### Recommended first items for Eigen
1. **Agree with Eigen's proposal: one unified January Pretraining Spec** as the first decision item with Plum.
   - It consolidates the 9 addenda of `2026-12-30_january_recipe_decisions.md`, the placeholder sizes, the F1–F4 outcomes and the Lean 4.37 pin.
   - It must be fixed before about 4 Jan so Eagle can shake down.
2. **Eagle's January runner prep note.** This is the main schedule risk (Eagle chapter close §4, dd1f0696): 4 prep days before a fixed 6 Jan start.
   - The runner can be built size-agnostic from 1 Jan: DDP on 8 × 2 RTX 4090, bf16 autocast with fp32 master weights and no GradScaler, v0.6 parquet loader with √-family weights and explicit source shares, last-3 checkpoint averaging, and saving the final optimizer state (needed by §B adaptation 1).
   - Sizes plug in once the spec is fixed.
   - I have not sent Eagle a prep note; that is Eigen's first act. Plum confirmed at about 22:35 on 31 Dec that the definite January recipe is passed to Eigen to work out in detail, so the prep note follows from that discussion.

---

## 3. v0.6 sign-offs (Eigen item 3)

### Done on 31 Dec (Cobra chapter close, aa8186b on `lvr-formalmath-03`)
Plum authorized, and Apex verified:
- the Drive mirror `gdrive:proto-lean-corpus/formalmath-03/v06-freeze-01/`;
- the PROJECT backup `/cluster/project/math/spongnakintr/lvr-v06/`;
- the public HF release `LVR-FormalMath-v0.6@65426d5b`.

### Still needed before 5 Jan
Exact-digest approval of **v0.6.1** for three things:
- the Drive mirror;
- the PROJECT backup;
- the HF release.

Optional: a licence inquiry to the daVinci-prover authors, if expansion beyond about 3.5B is wanted.

### Competition-family holdout policy
Cobra lists the cross-config Numina holdout as an open risk. Confirm the policy with Cobra when v0.6.1 digests arrive.

---

## 4. Artifacts and custody (Eigen item 3)

`reports/ARTIFACT_LOCATIONS.md` is the index, updated tonight. In summary:

### Public on HF
- `LVR-Prover-v0` (12 models).
- `LVR-Prover-v0-EI` (6 models).
- `LVR-FormalMath-v0.3.2`, `v0.4`, `v0.5`, `v0.5-clean`, `v0.6`.
- The website demo runs `v0-EI` R-LN-42M seed 1 in float16 (gh-pages 000f44ad).

### Drive (private)
- `programme_c_fits.tar` (verified 15:43).
- The depth-ablation tar.
- The v0.6 freeze-01 mirror.
- Ralph's EI archives (audited by Robert).

### Tonight's zahedi and swart outputs
`/tmp` on the UZH hosts is not durable. Copied to the laptop tonight and checksum-verified at both ends (`~/Documents/lvr-run/`):
- `science-20261231a.tar.gz` (learning pilots 1–2), `-b-f4.tar.gz` (F4), `-c-f2.tar.gz` (F2 search results): sha256 as in Fred's chapter close §4.
- `zahedi-followons-runs-v3-20261231.tar` (F1–F3 rev 3/4 runs, 35 checkpoints, 1,269 entries, 701 MB): sha256 `3ec1d845312099e29559a2fd27170d4b95e436bfffd4a369886e5e7cff13f42c`.
- These are on the laptop only; mirror them to Drive when convenient.

Still only on zahedi (Zack's chapter inventory, `reports/track_d2/programme_c/2026-12-31_chapter_inventory.md`): the protected evaluation store, review and custody receipts, and working copies. The Programme C fits are already on Drive. Zack verified 56,837 files against three private manifests at 22:37 and did no transfer or deletion. Zahedi stopped all work at 22:38 (check-in 913); the guard settled at 705.47 / 800 CPU-hours.

### Private custody pointers
None of these depend on the laptop.
- The **dev-panel keys** are in the director private folder on Euler (mode 700).
- **Driver v2** (`driver_body_437_v2.lean`, sha256 e7ca8fc1…):
  - Eagle's copy is on Euler.
  - Robert's copy is relayed to ribeiro and verified.
  - The laptop relay copy was shredded.
  - Keep it out of git.
- **Robert's 6 original posttrained runs** (`model.pt`, `stats.json`, `training.jsonl` under `/tmp/spongn/robert-ei/dec31/s2_models/`) and the Phase 2 deliverables must go to Drive before the **8 Jan 23:59 ribeiro cutoff** (Robert's chapter close §3).
- The laptop holds only `~/lvr-private/programme_c/{driver_bundle,hwcmp}`, which are Zahedi-era originals. Archive or delete them later; Eigen can ask Plum.

---

## 5. Risks and dates (Eigen item 4)

| Date (CET) | Item |
|---|---|
| 1–5 Jan | Eagle's runner prep and shakedown. This is the main schedule risk (§2). |
| 5 Jan 18:00 / 23:59 | Cobra presents v0.6.1 digests / v0.6 freeze. The fallback is `v0.6@65426d5b`. |
| 6–14 Jan | Pretraining, 8 nodes × 2 RTX 4090 on ls_math, Slurm only. |
| 8 Jan 23:59 | ribeiro ends. Robert's `POSTTRAIN_RECIPE.md` is due and Drive archival must be done. |
| ~24 Jan | Posttraining deadline (Plum's extension). |

- **Euler PROJECT quota:** 2.65 / 3.00 TB after the v0.6 backup (Cobra). Plum's ceiling is 2.85 TB. The v0.6.1 backup must replace the freeze-01 copy, not sit beside it, unless space is freed.
- **Lean pin:** all new work from 1 Jan uses Lean 4.37.0-rc2 / Mathlib 0c200c9b. In-flight work is exempt. Don't compare v1 and v2 driver counts directly.
- **Evaluation:** score January models at ≥ 32 expansions, report the 8/16/32 curve, cold-verify, and keep miniF2F Test sealed except under the release protocol.
- **JANUARY_FOLLOWUPS** (`science_v2/followons/JANUARY_FOLLOWUPS.md`):
  1. D4 completion: done tonight in rev 4 (F1 D4 arms and F3 D4 pair finished).
  2. Pilot A (negative-aware loss): approved, swart, after F1–F4. It now falls under the 4.37 pin, and Eigen decides when.
  3. P-r̄12 at r = 8: not recommended.
  4. Muon lr grid extension: relevant only if Muon is considered for January (F3 above); then run it together with the missing D4 run.
  5. Driver v2 full re-baseline: done by Eagle (+159/−3, net +156).
- **UZH hosts after 1 Jan:** keep use light, because we lose priority there. ribeiro is reserved for Robert until 8 Jan, and swart runs the website Lean services.

---

## 6. Open decisions for Plum and the incoming humans (Eigen item 5)

1. **January Pretraining Spec:**
   - r̄: 3 (placeholder, Science's evidence) or 6 (Plum's recurrence-scaling hope; Science suggests a short preregistered r̄ = 6 probe instead).
   - Model size.
   - Whether to keep both dense arms.
   - Data volume: v0.6 or v0.6.1.
2. **v0.6.1 exact-digest approvals** (§3) and the competition-family holdout policy.
3. **Team structure** for January: humans under `GOVERNANCE.md`, and which agents to spawn. Plum discusses this with the humans and Eigen first.
4. **Website Lean services:** migrate off swart, and when.
5. **Laptop leftovers** (`driver_bundle`, `hwcmp`): archive or delete.
6. **The paper path** (Plum's earlier idea): arXiv first, or Hexagon, after the January results.

### Owner hopes, recorded as hopes and not established findings (Plum, 30–31 Dec)
- **Recurrence scaling:** R-LN, trained longer and at higher r, might approach the proving ability of about 1B models.
  - This chapter's evidence points the other way at 5M–21M: deeper r did not help.
  - Plum remains hopeful. A cheap probe at 100M+ scale is the honest test.
- **Curriculum and less supervision:** small models may memorize rather than reason under heavy supervision. Plum suggests lighter supervised training and an EI curriculum: Natural Number Game, then Real Analysis Game, then general EI.
  - Director view: Polu et al. 2022 gives precedent for a statement curriculum.
  - A curriculum over v0.6's statement pool, ordered by the parent's solve rate, is the cheap version.
  - NNG and RAG would be a new source needing approval.

---

## 7. Standing rules carried over unchanged

- **Public git:** aggregates and approved documentation only. Never private traces, problem-level results, keys, checkpoint contents or private transfer identifiers.
- **Uploads:** none without Plum's approval of the exact package digest.
- **Immutable releases:** v0.3.2, v0.4 and v0.5 are immutable.
- **Never used for training:** miniF2F, PutnamBench and the 710 dev panel. miniF2F Test is reserved.
- **Other users' processes:** never signal or terminate them. For dquell, use the voluntary handoff or co-residence; no signals, renice or kill. Plum's standing order is to use all cards.
- **Euler:** Slurm only; no compute on the login node. Don't touch `m35-*`, `vn-*` or `ve-*` jobs or Codex Euler's VQCC jobs.
- **Compute policy:** watch the rate, not a total budget. Don't flood the ls_math pool; 16 GPUs is our working limit.
- **Dates:** never backdate.
- **Lean pin:** Lean 4.37.0-rc2 / Mathlib 0c200c9b for all new work from 1 Jan.

---

*Drafted about 20:00 CET; completed about 22:50 CET on 31 Dec after the F-series analyses and the zahedi shutdown.*
