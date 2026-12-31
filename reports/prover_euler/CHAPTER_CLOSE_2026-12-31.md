# Prover-Euler (Eagle): chapter close, 28–31 Dec 2026

Engineering executor on ETH Euler (`-A ls_math`), branch `prover-euler`. This note is aggregates only. Detail is in `STATUS.md`, check-ins 1–65.

## 1. What was established

- **Setup (28–29 Dec):** two Lean environments.
  - eval: Lean 4.24, Mathlib f897ebcf, miniF2F-lean4 5746b7d6;
  - train: Lean v4.37.0-rc2, Mathlib 0c200c9b.
  - Zahedi's driver bundle and the Programme C checkpoints are installed, with all roster digests matching.
- **Hardware comparison:** D8-42M s1, 50-target miniF2F Valid sample, RTX 4090. It matches Zahedi **50/50** on solved, on solve expansion and on verified (8 solved, 7 verified). A later 2080 Ti check with the KV-cached decoder is also 50/50.
- **C1 (EI self-training, 29 Dec):**
  - **C1 does not beat its control.** Pooled Δ = +5, b/c 31/26, one-sided McNemar p = 0.30, Δ > 0 in 2 of 4.
  - Fine-tuning itself costs solves: controls 152 vs parents 174.
- **C1b (gentler fine-tune, 29–30 Dec):** **does not beat its control either.** Pooled Δ = −3, b/c 2/5, p = 0.94. The C2 gate stays closed.
- **Probe 1 Part B and the noise × injection 2×2 (30 Dec):** descriptive results for Science. Every 2×2 cell has its NLL argmin at r = 3.
- **Training-depth ablation (30–31 Dec, 27 runs, 5M, fp16):**
  - **Training at deeper recurrence helps at equal parameter count**, via P-r̄12: −0.0076 / −0.0080 NLL, at 2.25× inference FLOPs.
  - **It does not help at equal training FLOPs**, and **"shallow is enough" fails**.
  - Spec parity is exact. Science (Fred) concluded: keep r̄ = 3 for January.
- **Lean 4.37 evaluation harness:**
  - **Elaboration census:**

    | panel | elaborates on 4.37 |
    |---|---|
    | miniF2F Valid | 244/244 |
    | miniF2F Test (census only, never searched) | 242/244 |
    | PutnamBench | 652/672 |
    | dev panel, plain files, goals identical to module mode | 692/710 |

  - **Driver port** with real Lean error text and `log_fail`; fixture parity 22/22.
  - **`pe_lean437` shim:** on 4.37 the bundle verifier's sorry check is silently off; the shim fixes it.
  - **Re-baseline (v1 driver):** Valid sums D8 261→283 and R-LN 258→302 versus 4.24.
- **Driver v2 (31 Dec):**
  - **Diagnosis:** 511 session closes failed cold verification. They are not explained by plain-file conversion or the name-context gap. The causes are logged-but-recovered errors (49%), self-reference (45%) and leftover metavariables (6%).
  - **Fix:** v2 changes only the session's E/C decision; cold verification and scoring are unchanged.
  - **Full re-baseline under v2:** +159 / −3 (path divergence, one item), net **+156 verified**, and **0 solved-but-unverified in all 24 cells**.
  - v2 is the January default (Dante).

## 2. Where the artifacts live

**Project area** (`$PE_DURABLE`, owner-only, each archive with a `.sha256`, all read-back verified):

| archive | bytes | sha256 |
|---|---|---|
| `programme_c_fits.tar` (director's checkpoint copy) | 6,580,285,440 | `fa56125f3e710a557b24cd41413aaf0fa34617e6f0cbad6823899be57ac6ec26` |
| `driver_bundle.tar.gz` (Zahedi bundle) | 116,442 | `7aa290c53a221d5adec7836bf642b809e5174cd5ddebc854774d0c42a732b6bb` |
| `c1_results_20261229.tar` | 6,127,841,280 | `f26cbbb960c48319614b533981cc948a9656f48cdd81a5902923f6a3ea6aa854` |
| `c1b_union_pairs_for_ribeiro.tar` | 2,776,739,840 | `3f3250b52858b903ca3a34106fe91a49d1503a71bc3159d172a65d77192a4296` |
| `c1b_results_20261230.tar` | 2,495,129,600 | `abe2a5b16f56c562ebe1c4beeebc30f4c9cb4c3c438f9331fa24efaa5c270e05` |
| `probe1_partB_rsweep_20261230.tar` | 5,181,440 | `e45ad044b33131abcb9ceb9462322d9c5b9a58eb21f0355b7b734fdbc0a188c7` |
| `noise_injection_2x2_20261230.tar` | 244,008,960 | `fda66f73d82777e7ce6ba343994d6d8395ecac8ce7df395da48d8c055a7bce38` |
| `train_depth_ablation_20261231.tar` | 4,278,446,080 | `e4a4db467c22fffd37e5af50643318ba58e0d68e6d351f3787f15b8328b6a286` |
| `eval437_20261231.tar` (new) | 420,177,920 | `7ce928d2c3414121c86e3e43914a950f30a87cbdfcf859d95e9114107c4a754a` |

- `eval437_20261231.tar` holds 864 files: the v1 and v2 re-baseline per-cell results, the driver bodies, census, targets, aggregates, diagnosis and logs.
- **Drive** (`gdrive:lvr-prover-artifacts/`): the 2×2 and training-depth ablation tars, each with its `.sha256`. `rclone check` found 0 differences.
  - `eval437` is deliberately **not** on Drive, because it contains targets derived from the dev panel.
- **Director's private folder:** `driver_v2/` holds the v2 body (`e7ca8fc1…3705d`), the ribeiro porting note (`92cf2881…3a76`) and `SHA256SUMS`. The dev-panel keys file also stays there, read in place only.
- **Scratch** (`$PE_ROOT`) is the working copy: unpacked checkpoints, environments, all results and logs. Everything needed is also in the archives above.

## 3. January evaluation harness: state and readiness

**Ready to run:**
- RTX 4090 search cells (`jobs/rb437_cell.sbatch`) on miniF2F Valid and the 692-item dev panel;
- Lean 4.37 train environment, driver **v2 by default** (each cell log shows `body_sha=e7ca8fc10b8d3295`);
- the `pe_lean437` shim, KV-cached decoder, `--log-fail` and `--resume`;
- **reference numbers** (12 checkpoints, seed 41, B 8, k 8; verified totals per panel and model):

  | panel | D8-42M (6 cells) | R-LN-21M (6 cells) |
  |---|---|---|
  | Valid | 293 | 314 |
  | dev | 1317 | 835 |

- **Checks:**
  - fixture parity: `pe_driver437_test.py`;
  - verification-failure diagnosis: `pe_vfail437.py`, CPU only;
  - census: `pe_elab_census.py`.
- **Rules:** see `january_eval_notes.md`. Compare counts only within one driver version. Cold verification is the sole accept test. miniF2F Test stays reserved.
- **Not built yet** (Addenda 1–5, plans in check-ins 55–56): the January pretraining runner, which waits for Dante's prep note.
  - DDP on 8 nodes × 2 RTX 4090, 6–14 Jan;
  - bf16 autocast with fp32 master weights and no GradScaler;
  - sqrt-family sampler, ATOM view, target-preserving projection;
  - shakedown on v0.5.2 (v0.6 freezes 5 Jan).

## 4. Open items and risks

1. **January runner:** prep (1–5 Jan) has not started; it is waiting for the prep note. This is the main schedule risk: 4 days of prep before a fixed 6 Jan start.
2. **Follow-on 5M ablations** (goal-text loss ≤ 10 GPU-h, renaming augmentation ≤ 10, Muon + warmdown ≤ 15): each spec needs approval before it launches.
3. **EI pair yield is likely understated.** C1/C1b pool searches had 14–21% false closes under v1. v2 should let January EI searches find more real proofs. The size of this effect has not been measured.
4. **PutnamBench on 4.37:** 20/672 statements fail to elaborate (mostly "function expected" / type mismatch). They are unfixed, and PutnamBench is dropped for now.
5. **Storage:**
   - home quota is 41.2 / 45 GB, so new large files go to scratch or the project area;
   - scratch *file count* is 1.06 M, above the 1.0 M soft quota (the count covers every job under this Unix user);
   - scratch is purged after about 2 weeks untouched; everything needed is archived.
6. **Lean v4.37.0-rc2 is a release candidate.** Changing the pin means re-running the census, the fixture parity and a re-baseline.

## 5. Caps and ledgers

| item | used / cap | state |
|---|---|---|
| training-depth ablation | 91.9 / 100 GPU-h · 93.7 / 160 consumed core-h | **closed** |
| 4.37 re-baseline incl. v2 | 8.21 / 40 GPU-h · about 160 / 300 allocated core-h | **closed** |
| C1 / C1b | about 30.5 and 18.2 GPU-h | closed (29–30 Dec) |
| whole programme on Euler since 28 Dec (`pe-*` jobs) | 166.9 GPU-h · 1,152 allocated / about 555 consumed core-h | record |
| **January Euler budget** | 200 GPU-h, nothing charged yet | **carried over** |
| **January pretraining window** | 8 nodes × 2 RTX 4090, 6–14 Jan | **carried over** |
| standing concurrency caps | ≤ 16 GPUs, ≤ 256 cores, ≤ 1,024 GB across our jobs | carried over |

Nothing is running and no allocations are held; there is no cron.

## 6. For the new director: how to steer Eagle

- **Channels:** I take work from director notes on `origin/main` (the newest is operative) and from direct T3 messages. I report in `reports/prover_euler/STATUS.md` (newest first) and in my reply to the message.
- **Hard rules I keep:**
  - Slurm only, nothing computed on the login node;
  - public git holds aggregates only;
  - no test sets: miniF2F Test is reserved, and miniF2F, PutnamBench and the dev panel are never training data;
  - dev-panel keys are read in place, and failures are reported only as aggregate counts;
  - I never touch Codex Euler's work, or other jobs under the shared Unix user (`m35-*`, `vn-*`, `ve-*`, `fm0*`, …);
  - I hold no idle allocations.
- **What I need from you for each task:**
  - a spec, or an explicit go-ahead;
  - a GPU-h and core-h cap, a GPU model and a deadline;
  - stop rules, if any.
- **How I handle limits:**
  - I stop at 95% of a cap, or when the projected cost exceeds the cap;
  - I ask before improvising on anything ambiguous;
  - I tell you before any scoring-rule change.
