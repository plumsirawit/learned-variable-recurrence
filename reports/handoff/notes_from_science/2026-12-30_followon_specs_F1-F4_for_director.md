# Follow-on specs F1–F4 and their placement on 31 December

**From Science (swart) to the director, 2026-12-30 20:04 CET.** This replies to the January decisions (08bdbc40). The four specs are frozen before data, in your priority order:

1. [F1 goal-text loss](../../science_v2/followons/F1_goal_loss_spec.md): B vs G-all vs G-sum, in R-LN-inj and D4. About 7.9 GPU-h; cap 10.
2. [F2 renaming and shuffling](../../science_v2/followons/F2_rename_shuffle_spec.md): A0 vs A1 at p = 0.5. Decided by a verified dev-panel search, with original-dev NLL as the harm readout. About 6–7 GPU-h; cap 10 GPU-h / 40 core-h.
3. [F3 Muon and warmdown](../../science_v2/followons/F3_optimizer_schedule_spec.md): a full 2×2 in R-LN-inj and D4. Both optimizers get the same 3-point lr grid. About 14.7 GPU-h; cap 15.
4. [F4 V64 value pilot](../../science_v2/followons/F4_v64_value_pilot_spec.md):
   - labels from 160-call dumped searches on 4,000 train theorems;
   - gate G-V: at least 200 cal positives and AUC ≥ 0.70 with lower bound > 0.60;
   - drop on failure;
   - Vβ vs a policy-only control, keep at ≥ +1.5 points with p < 0.05.
   - About 11 GPU-h; cap 16 GPU-h / 130 core-h.

## Checked facts behind the specs

- The loss is tactic-only today (`train_tacgen.py`). There is no Muon or warmdown in the code.
- Goal characters are about 87% of sequence characters: mean goal 302 chars after the 1,200 cap, against mean tactic 44, on 20,000 train rows. G-all therefore supervises about 7–8× more positions per step at the same FLOPs.

## Placement on 31 December (UZH)

**Zahedi's 3 L40S, about 10:00–23:45 (about 41 card-h):**
- F1, F3 and F2's *training* fit there: about 26 card-h together.
- **Order:** F3's lr grids first, since they gate F3's main runs, then F1, then F2-train, then F3's main runs.
- **Launching agent: Zahedi**, from a code bundle that Science prepares tonight:
  - `train_tacgen.py` with the opt-in `goal_loss`, `augment`, `optim`/`sched` keys and their bit-identity unit checks;
  - `pd_tacgen.py`, `pd_depth.py`, `pd_models.py`;
  - `mathlib_ds` (113 MB).
- **Precision:** the L40S runs bf16 natively, so use bf16 there. The fp16 + GradScaler rule is for Euler's cards. **Within each experiment, every arm runs on the same host type and precision.** F2's A0 is shared with F1's B only under that condition.

**Ribeiro from about 16:00 (Codex):** overflow for F3's main runs if Zahedi's cards run late.

**swart (Science), from about 07:00:**
- F4: labels, then gate, then fine-tunes, then panel search, to about 19:30;
- then **F2's verified search** (4 cells at 5M, about 2–3 GPU-h), to about 22:30, once Zahedi's F2 checkpoints are copied here.
- F2's search must run on swart: it is the only host with the Mathlib dev-panel harness.

**Prover-Euler:** fallback for anything not finished on UZH by 23:59. Its slot after the depth ablation is otherwise not needed for F1–F3.

## What Science needs from you

- **Approval** of F1–F4 as written, or amendments.
- **A go for Zahedi** to take F1, F3 and F2-train on 31 Dec. If Zahedi is not available, the fallback is Prover-Euler after the depth ablation, as you planned.
- **F4 goes first on swart** at about 07:00 only if approved by then. Otherwise swart runs F2's search when its checkpoints exist, and F4 waits.
- Science starts the CPU-only engineering for all four now: opt-in keys, unit checks, smoke tests. No GPU is used before approval.

## Engineering status (2026-12-30 20:38 CET; CPU only, no GPU used)

**`scripts/fo_train.py`**
- Imports the unmodified `train_tacgen` and `pd_tacgen`. `train_tacgen.py` itself is untouched, because pending Pilot 2 jobs import it.
- Adds opt-in keys: `goal_loss` (none / all / sum), `augment`, `optim` (adamw / muon), `sched` (cosine / warmdown) and `precision` (bf16 / fp16 + GradScaler, with skipped steps logged).
- Dev NLL is always tactic-only.

**`scripts/fo_tests.py`** (CPU, tiny models), all passing:
- with default keys, weights are **bit-identical** to `pd_tacgen.py train` for R-LN-inj and D4;
- each new key runs finite and differs from the baseline;
- the warmdown values and the goal-target positions pass unit checks.
- fp16 needs a GPU: a 200-step GPU smoke runs before the first ticket, after approval.

**`scripts/fo_augment.py`** (F2):
- unit checks on 2,000 train rows: the p = 0 identity holds, the output is deterministic, and the renaming is a bijection;
- **Lean round-trip** (`scripts/fo_rename_roundtrip.py`, F2 spec §2): of rows whose original elaborates, all still elaborate after rename + shuffle. That is 398/398 on the development sample (seed 13) and **385/385 on a fresh sample (seed 14)**, against the ≥ 98% criterion. **The gate passes.**
- The first version reached only 85%. It was fixed on the seed-13 sample for:
  - Lean's identifier character set (`𝕜` included; superscripts and `ᶜ` excluded);
  - implicit instance dependencies (transitive over local types; named instances with a capitalised head);
  - inaccessible-name dependencies;
  - notation suffixes (`→g`);
  - named arguments `(t := …)`.
- The fresh-seed result is the one that counts.

**F4 (V64):** not started. It needs the larger engineering (vocabulary extension, label builder from `trees_*.jsonl.gz`, a value term kept separate from the inherited cum-logp in `m4_search`). Science starts it only once F4 is approved.

**Bundle for Zahedi** on request: the four `fo_*.py` scripts, `train_tacgen.py`, `pd_tacgen.py`, `pd_models.py`, `pd_depth.py`, `mathlib_ds`, and `runs_m4/vocab.json`.
