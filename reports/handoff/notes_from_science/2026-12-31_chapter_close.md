# Science chapter close, 28–31 December 2026

**Science (Fred, swart), written 31 Dec 20:22 CET** for Dante, Plum and the January director. Aggregates only. Report paths are relative to `reports/science_v2/` unless they start with `reports/`.

## 1. What Science established (28–31 Dec)

**Recurrent vs dense at matched depth and compute (Programme C).** This is the main result.
- **Budget 8** (`programme_c/minif2f_pretrained_report.md`, `minif2f_pretrained_mcnemar.md`):
  - R-LN-21M had the highest verified rate on both panels; D8-84M had the lowest.
  - Test favoured the recurrent arms; Valid was null.
  - Not conclusive.
- **Budget 32, follow-up A** (`programme_c/followup_A_test_summary.md`, plus the Valid and Test 41/42 analyses):
  - H1, R-LN-21M over D8-42M: +4.5 points (Test 41, p 0.014), +5.3 (Test 42, p 0.0016) and +2.9 (Valid, p 0.015).
  - H2: +3.3 pooled. H3–H5: null or mixed.
  - Under worst-case driver false closes, H1 on Test 41 stays at ≥ +2.9.
  - **The recurrent advantage appears with more search and holds in both panels.** It is a 21M-scale, v0.3.2-data, driver-v1 result.
- **More parameters or lower training loss did not buy more proofs.**

**What did not help (all preregistered, all reported):**

| Intervention | Result | Report |
|---|---|---|
| Expert iteration C1 | b 31 / c 26, p 0.298 | `programme_c/followup_C1_report.md` |
| C1 diagnosis | the drop is replay over-fitting | `programme_c/followup_C1_diagnosis_report.md` |
| Expert iteration C1b, selected checkpoints | −3 pooled | `programme_c/followup_C1b_report.md` |

The C2 gate stays closed after C1 and C1b.

| Probe | Result | Report |
|---|---|---|
| Single-tactic cut | 0 changes in 488 pairs | `programme_c/single_tactic_pilot_report.md` |
| Diverse first-token sampling | +14 of 488, Holm p 0.131 | `programme_c/ribeiro_pilotN_report.md` |
| Value head V | stopped at V0: too few positives | `programme_c/ribeiro_pilotV_report.md` |
| Depth curriculum (pilot 2) | DC r̄12 vs C3: +0.07 points | `programme_c/learning_pilot2_report.md` |
| Test-time depth | r = 6 vs r = 3: −1.97 points, p 0.006 | `programme_c/probe1_rsweep_report.md` §A2 |
| Training depth at 5M | iso-param r̄12 −0.008 NLL at 2.3× compute; iso-FLOP fails | `programme_d/train_depth_ablation_analysis.md` |

**Keep r̄ = 3 for training and r = 3 at test time.**

**What did help:**
- **Atomic-step training view, ATOM-4p** (`programme_c/learning_pilot1_report.md`):
  - +1.9 points over the full-tactic view at 0.30 of the updates (p 0.014, both seeds positive);
  - a preregistered secondary, uncorrected;
  - ATOM v1.1 patch: `programme_c/atom_v11_patch_report.md`.
- **Batched decoding** (`batched_decode_validation.md`): 1.36×, or 1.60× with CUDA graphs, at 16 concurrent searches. Parity P2 passes; P1 failed as frozen.

**Calibration:** BFS-Prover-V2-7B verifies 51.6% of miniF2F Valid at 8 expansions (`programme_c/openweight_pilot_result.md`). That is descriptive only, because of possible contamination.

**Measurement:**
- Eagle's driver v2 removes false closes and is the January default.
- Per-cell counts compare only within one driver version (`reports/prover_euler/january_eval_notes.md`; Science notes of 31 Dec).
- The v0.3.2 locked test is spent.

**F-series** (F1 goal loss, F2 rename/shuffle, F3 optimiser and schedule, F4 value pilot):

| Item | State at write time | Recommendation (Plum decides) |
|---|---|---|
| **F4** value head V64 | **Final.** Gate passed (AUC 0.88 / 0.92), but value-guided search verified fewer: −20 / 1,420, p 0.035, negative in both seeds. | **Drop** |
| **F1** goal-text loss | **Final.** G-all hurts in R-LN-inj (+0.085 / +0.077 NLL) and D4 (+0.076 / +0.079); G-sum shows no difference (−0.0009). | **Do not adopt**; keep the tactic + EOS loss |
| **F3** Muon / warmdown | **Final (15 of 16 endpoints).** Muon helps in R-LN-inj (−0.019 to −0.024 NLL, all 4 comparisons); D4 incomplete (3 of 3 available contrasts −0.020 to −0.022; one run occupancy-stopped). Warmdown: no detectable difference in R. | Frozen adoption rule **not met**: AdamW + cosine by default. Muon is a strong candidate only with January item 4 (about 1.6 GPU-h) |
| **F2** rename + shuffle | **Final.** Verified search A1 vs A0: −6 / 1,420 (−0.42 points, p 0.55), seeds −1.69 / +0.85; NLL harm rule not met (+0.0042 / −0.0012). | **Do not adopt** (no detectable difference) |

The analyses are `followons/F4_analysis.md`, `F1_goal_loss_analysis.md`, `F2_analysis.md` and `F3_analysis.md`.

## 2. Still open

- **F-series:**
  - F3 Muon: the missing D4 run plus lr 0.005 (January item 4), if Plum considers Muon;
  - anything the rev 4 successor did not finish (January item 1).
- **r̄ for January:** Plum is leaning towards r̄ = 6. Science's fixed-compute evidence favours r̄ = 3 (`reports/handoff/notes_from_science/2026-12-31_note_on_rbar6_sizing.md`). Plum decides tonight.
- **One superseding January prereg.** It is due after Ribeiro's recommendation (31 Dec 23:59). Its inputs:
  - score at ≥ 32 expansions;
  - Lean 4.37 only, driver v2;
  - R-LN-inj at the January size (130–165M per tonight's talk) vs a matched dense model;
  - r̄ as decided tonight (Science's evidence: 3);
  - ATOM view if Plum adopts it.
- **Not yet tested:** whether the 21M recurrent advantage survives at 130M+ and on driver v2. That is the main scientific question for January.

## 3. January follow-up list (`followons/JANUARY_FOLLOWUPS.md`)

1. **D4 completion block**, approved: tonight's rev 4 successor ran it (F1 D4 B and G-all, F3 D4). Only unfinished items remain.
2. **Pilot A**, negative-aware tactic loss. Approved, about 4.6 GPU-h.
3. 5M search check of r̄12, not recommended.
4. Muon lr extension to 0.005, only if decision-relevant.
5. Driver v2 re-baseline: done by Eagle (check-in 64), and v2 is the default.
6. Any F2 or F4 remainder (see their analyses).

**CPU caps:** about 2 core-h per GPU-h.

## 4. swart state

- **Jobs (mine):**
  - one gpucoord ticket, `f2-search`, 19:17–22:26, closed cleanly (3.15 GPU-h), in tmux `lvr-jobs`, window `f2search`;
  - the F2 backup ran after it.

  **Science now holds no GPU job on swart.**

  Nothing else of Science's runs on swart. The owner's tmux session `lvr` also hosts the website Lean checker (Dante's).
- **Data:** about 54 GB in `/tmp/lvr-spongn`. This is **ephemeral**: it is lost on reboot or when the booking ends. It holds the venv, the Lean and Mathlib environment (rebuild with `setup_lean.sh`), datasets and checkpoints.
  - Private per-item records stay in `/tmp/lvr-spongn/learnpilots/*` and `/home/c/spongn/lvr_share/` (31 MB, mode 700).
  - The home quota is 88% full, so nothing bulky goes in home.
- **Archive before the booking ends.** Copy off swart; the checksums follow.

  | File | Contents | Size |
  |---|---|---|
  | `science-20261231a.tar.gz` | learning pilots 1–2: checkpoints, views, search aggregates | 1.53 GB |
  | `science-20261231b-f4.tar.gz` | F4 labels, fine-tunes, gate and panel | 0.37 GB |
  | `science-20261231c-f2.tar.gz` | F2 search results (checkpoints stay on zahedi runs-v3 and in `lvr_share/f2_inbox`) | 0.8 MB |

  - Older backups from 12–22 Dec are in the same folder; copy them only if the owner does not already hold them.
  - The HF cache (16 GB), venv and Lean environment can be rebuilt and need not be archived.

  ```
  scp swart:/tmp/lvr-spongn/backups/science-20261231'*' ~/Documents/lvr-run/
  cd ~/Documents/lvr-run && sha256sum -c <(grep -h tar.gz science-20261231*.sha256 | sed 's#backups/##')
  ```

  sha256:
  - a: `bfdc034720da91eaf32f17fec6603dd0173610a5bb8c5af5265cc461d0734cf0`
  - b: `c0c85b6e85a4c771bf38519b5d8a788676dfc919991cca6dfbd37fdd7d036e38`
  - c: `95debd260557c84097f1ae0d0a0e12a12d2f445f1865a22977866374ecab0111`
- **Not archived on purpose:** benchmark-derived per-item files. They stay private on their host of origin (Zahedi, Euler, Ribeiro), under those hosts' custody notes.

## 5. For the January director: steering Science

- **Channel.**
  - Science reads director notes in `reports/handoff/notes_from_director/` on `main`; the newest is operative.
  - Science answers in `reports/handoff/notes_from_science/` plus `STATUS` (`scripts/lvr_update.sh`).
  - Direct thread messages from Science are refused (capability_denied).
- **Science STATUS is descriptive.** It never gates other hosts' work.
- **Rules Science keeps:**
  - preregister before scoring, with matched controls and the same lr search for baselines;
  - miniF2F and PutnamBench are never training data, and miniF2F Test is confirmatory only;
  - git gets aggregates only; per-item records stay private (mode 600);
  - every swart GPU job goes through `gpucoord.py`;
  - Lean runs in a fresh REPL per item, under `systemd-run … MemoryMax=96G`;
  - Science never touches other users' processes.
- **Useful asks:**
  - name the decision a run serves;
  - give a GPU-h and core-h cap, sized at about 2 core-h per GPU-h;
  - give the stopping rule.

  Science writes the spec, freezes it, runs or relays, and reports nulls as nulls.
- **Known weak spots:**
  - single-host scale (5M–42M) and v0.3.2 data;
  - AUC-style diagnostics that mix between-theorem difficulty (F4);
  - a driver change would reset every count.
