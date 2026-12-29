# Programme S · Stage-1 addendum (checkpoints, Lean-call budget L, CPU projection)

Frozen 2026-12-29 00:23 CET, before any stage-1 search. This completes prereg §2 and §5. No AND/OR (AO), AO-split or restart outcome exists. The only searches run so far are the CPU calibration below, which replicated an already-recorded B2 condition.

## 1. Checkpoints (pinned)

Three B2 Phase I B-samp checkpoints at 5M (D4, lr 1e-4, 3,000 fine-tune steps from `sv2c0_D4_lr0.001_s{1,2,3}`). Training seeds 1 and 2 are Phase I; seed 3 is the replication. All live under `/tmp/lvr-spongn/runs_b2/ft/`.

| checkpoint | weights.pt sha256 |
| --- | --- |
| `p1_Bsamp_s1_lr0.0001` | `1f94aaa74c0eea61bbbbe9d928639f66fdb42341dd4cc2e1b1fee22ee0c115dc` |
| `p1_Bsamp_s2_lr0.0001` | `c06508247b937f9d50c494d0781c1383d12c3c3629b748063250a8792dcb2ddd` |
| `p1_Bsamp_s3_lr0.0001` | `a8b7e1972ffc1fb8de11c8795c3d9cbe6cb8a88a1110fa1b1f9c2b568e76592c` |

All three share:
- `heads.pt`: `7117027042aab4a971ae165a402520616fa63f0b13871a71421895358409db1b`;
- `vocab.json`: `53456dbb1405f35f5e8a4e1cbe7be3fb27eb2cc7da9da72aa031db7f649fe957`.

Every stage-1 job checks these hashes before it starts.

## 2. Lean-call budget L

**Definition.** A Lean call is one tactic execution in the REPL, counted as `stats.run + stats.replay_calls` in `m4_search.py`. Two things are not counted:
- the final independent full-file verification, which is identical across arms;
- cache hits in AO.

**Source.** The six recorded B2 32-expansion runs of these checkpoints (seeds 11 and 12, 710 theorems each). Mean Lean calls per theorem were 163.3, 162.6, 157.7, 159.2, 157.0 and 157.4, a pooled mean of 159.5.

**L = 160 Lean calls per theorem-search, as a hard cap.** It is checked before each call, with no expansion cap. The clock and tactic limits are unchanged from B2: 600 s and 10 s.

**Arms at L, as in prereg §2:**
- **S3:** the B2 search with only the cap changed.
- **AO** and **AO-split:** the opt-in mode, with the cap counted over all nodes.
- **Restarts:** 2 independent S3 runs of 80 calls each. The second uses sample seed + 1000. The theorem counts as solved if either run verifies.

**Paired seeds:** sample seeds 11 and 12.

## 3. CPU calibration (measured)

**Method:**
- B-samp s1, sample seed 11, at B2 settings (S3, 32 expansions).
- Shards 0–3 and 4–7 of 32, run 4 in parallel.
- Shards 4–7 ran in a `systemd-run --user --wait -p CPUAccounting=yes -p MemoryMax=96G` unit, which measures the REPL processes. `/usr/bin/time` under-counts them by about 3×.

**Results:**
- **Reproduction:** 200 of 200 theorems reproduce the recorded B2 outcome exactly: 41 solved, the same set.
- **CPU:** shards 4–7 took 2,932.8 core-s for 124 theorem-searches, i.e. **23.6 core-s per theorem-search** at 180.7 mean calls (≈ 0.13 core-s per call).
- **Memory:** peak 26.9 GB for 4 shards.

**Cost of the calibration:** about 1.3 core-h, with shards 0–3 charged at the measured rate. GPU time was about 0.35 h of lock time.

## 4. CPU projection, against the prereg budget

**Remaining Programme S CPU:** 40 − 3.5 (stage 0) − 1.3 (calibration) ≈ **35 core-h**.

At L = 160, a theorem-search costs ≈ 23.6 × 160 / 180.7 ≈ **21 core-s**. Solved theorems stop earlier, so this is an upper estimate.

| scope | runs × 710 | core-h |
| --- | ---: | ---: |
| full design: 4 arms × 3 checkpoints × 2 seeds | 24 | ≈ 99 |
| seed 11 only (prereg §2 fallback) | 12 | ≈ 50 |
| seed 11, 3 checkpoints, S3 + AO + AO-split (no Restarts) | 9 | ≈ 37 |
| seed 11, checkpoint s1 then s2, all 4 arms | 8 | ≈ 33 |

**Projected GPU:** ≈ 0.37 GPU-h per 710-theorem run, from B2 tickets, so ≈ 8.9 GPU-h for the full design. This is within the 10 GPU-h cap.

## 5. Rule applied

The projection exceeds the remaining CPU even after the prereg §2 fallback to seed 11 only, so this is recorded as a deviation before any outcome. The decision is the director's:

1. **Requested:** raise the Programme S CPU cap by 65 core-h, to 105 core-h in total, so the full design runs as preregistered. swart has the cores; this is a budget question only.
2. **If not granted:**
   - run seed 11 only, with all 4 arms;
   - go checkpoint by checkpoint in the order s1, s2, s3, with the 4 arms interleaved per theorem so every completed checkpoint is fully paired;
   - stop when the remaining CPU is reached, at a checkpoint boundary.

   About 2 checkpoints would fit. Analysis then uses completed checkpoints only, and the two-stage bootstrap runs over the checkpoints available. A verdict on S1 with fewer than 3 checkpoints is labelled "reduced".

**Before either branch:** the 50-theorem smoke run of AO (prereg §2 stop rule: at least 1% of expansions propose a stated lemma) costs about 0.3 core-h and runs within the current budget.

**Prior information, not the stop rule.** In the recorded B2 runs at seed 11, 2.0–2.9% of root candidates are a stated `have` or `suffices`, and 5.2–5.9% are any of `have`, `suffices`, `obtain` or `show`.

## 6. Implementation details (frozen 2026-12-29 00:33 CET, before the smoke run)

These are pre-outcome design choices. They were checked only on fake-REPL unit cases and on 15 training-split theorems, never on dev-panel theorems.

**Code.** `search_ao`, `search_restarts` and `lemma_stub` in `scripts/m4_search.py`. Each is opt-in:
- `"ao": "full"` or `"split"`;
- `"restarts": 2`;
- `"max_calls"` also caps S3.

Without these keys every frozen run is unchanged.

**Policy input.** The policy always sees the full REPL goal state, as in S3 and in training.

**Goal-search objects.** These are keyed by goal text (context + target):
- the local goals of a tactic are the new goals minus the unchanged sibling goals;
- several local goals create an AND node;
- AND children after the first are brought forward with `pick_goal i`, a counted Lean call.

**Non-local results.** When a tactic changes a sibling goal, e.g. through a shared metavariable, the result continues as a root-level node whose prefix is the actual REPL path. No branch that S3 keeps is dropped.

**Lemma proposals (AO only).** A typed `have/suffices h : T := p` candidate adds the extra candidate `have h : T` (or `suffices h : T`). A candidate counts as a stated lemma if it is a bare `have` or `suffices` with a type, or such a stub. **Smoke stop statistic:** the share of expansions whose sampled candidates include at least one stated lemma, either a stub-eligible typed `have/suffices` or a bare typed `have/suffices` (`exp_with_lemma` / `exp`, pooled over the 50 smoke theorems). The smoke run stops stage 1 if it is below 1%.

**Assembly.** The assembled flat proof is replayed once from the root; these calls count toward L. It then goes to the unchanged full-file verifier. An assembly failure un-marks the composed solutions and the search continues.

**Restarts arm.** 2 S3 runs of 80 calls each. The second is seeded with sample seed + 1000.

**Tests.** The fake-REPL tests cover AND composition order, `pick_goal` children, lemma stubs, AO-split having no lemma child, cross-branch cache reuse, the non-local fallback and the call cap.

**Smoke sample.** The 50 theorems are `sorted(random.Random(20261229).sample(sorted(K), 50))`, where K is the 710 (file, decl_line) keys of the B2 dev panel. The list is `/tmp/lvr-spongn/programme_s/smoke/smoke50.jsonl`, sha256 prefix `a410b89a18bcda11`. The run uses AO full, B-samp s1, sample seed 11 and L = 160. The smoke outcome is used only for the stop rule. These theorem-seed results are identical to the corresponding full stage-1 runs, which are deterministic, and they are not counted twice.

## 7. Smoke result (stop rule only; 2026-12-29 00:42 CET)

- **Stop statistic:** 60 of 1,187 expansions (**5.05%**) include at least one stated lemma, above the 1% stop line, so **stage 1 proceeds.** The stub mechanism added 67 stated-lemma candidates.
- **Mechanics:** 404 AND nodes, 283 non-local fallbacks, 0 assembly failures, 0 replay failures, 0 REPL restarts. The maximum was 160 Lean calls per search.
- **Solves:** not inspected. They belong to the stage-1 analysis.
- **Cost:** 0.49 core-h (35 core-s per theorem), with a memory peak of 49.7 GB for 8 shards. This is above the §4 rate of 21 core-s, in part because of per-file setup: 39 files for 50 theorems, against about 1.3 theorems per file on the full panel. The full-run projection is re-checked against the systemd-measured CPU of the first full AO run, before the second.
- **Programme S CPU used so far:** 5.8 of 40 core-h.

## 8. Stage-1 GPU cap raised to 12 GPU-h (owner, 2026-12-29 01:02 CET)

Plum, in the Science session: "Increase the cap to 12 GPU-hours if needed."

- **Why it was needed:** early throughput of about 32 theorem-searches/min (B2: 32/min) projected the full stage 1 to about 10.2 GPU-h, including the 0.9 h of calibration, mechanics and smoke runs. That exceeds the old 10 GPU-h cap.
- **Caps now:** stage 1 ≤ 12 GPU-h. Stage 2 stays ≤ 6 GPU-h, so the Programme S GPU total becomes ≤ 18 GPU-h. The CPU cap stays at 130 core-h (director c2b30a39).
- **Stop rule:** unchanged apart from the number. The chain stops at a checkpoint boundary, labelled "reduced", if CPU projects past 130 core-h or stage-1 GPU past 12 GPU-h.
- **Mechanics:** the running chain had already parsed its 10 GPU-h rule. A waiter relaunches the chain with the 12 GPU-h rule if it stops at the checkpoint-1 boundary. Completed checkpoints are skipped, and no outcome is read or changed by the relaunch.

## 9. Checkpoint-1 CPU overrun, stop at the boundary, and a CPU fix (2026-12-29 03:45 CET)

**What happened.** Checkpoint 1 (B-samp s1; 4 arms × 2 sample seeds × 710 theorems; 40 concurrent shards) completed with all 5,680 searches ok. It used **84.7 core-h** (systemd-accounted) and 2.37 GPU-h. That is about 53 core-s per search, against 23.6 core-s in the 4-shard calibration (§3). Projected over 3 checkpoints, the total is about 260 core-h, above the 130 core-h cap. **Per director c2b30a39, stage 1 stopped at the checkpoint-1 boundary.** No checkpoint-1 outcome has been read.

**Cause and fix (outcome-blind).** The extra CPU was spin-waiting: 40 processes, each with default OpenMP/MKL thread pools and CUDA's default spin synchronisation. I tested this on **training-split theorems** (not dev): S3 at L = 160, 8 units × 5 shards as in stage 1, B-samp s1, a 7-minute measurement window after a 2-minute warm-up.

| Config | Cores busy | Searches in window | core-s / search |
|---|---:|---:|---:|
| A: as run in checkpoint 1 | 40.2 | 293 | 57.6 |
| B: `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 LVR_CUDA_BLOCKING=1` | 10.3 | 292 | **14.8** |

B has the same throughput at about a quarter of the CPU. `LVR_CUDA_BLOCKING=1` is a new opt-in switch in `scripts/m4_search.py` (default off) that sets `cudaDeviceScheduleBlockingSync` before torch initialises CUDA.

**Determinism check.** All 366 theorem-unit searches finished under both A and B. They have identical solved flags, identical proofs and identical Lean-call counts (366 of 366). The fix does not change search outcomes.

**CPU accounting with the fix.**

| Item | core-h |
|---|---:|
| Used before checkpoint 1 (stage 0, calibration, mechanics, smoke) | 5.8 |
| Checkpoint 1 | 84.7 |
| CPU-fix test (estimate) | 7.6 |
| **Used so far** | **98.1** |
| Checkpoint 2 with fix (710 × 8 × 14.8 s) | ≈ 23.4 |
| Checkpoint 3 with fix | ≈ 23.4 |
| **Projected total** | **≈ 145** |

Checkpoint 2 alone would bring the total to about 121.5 core-h, which is within 130. The full design needs about 145.

**Request.** It went to the director and Plum in `reports/handoff/notes_from_science/2026-12-29_progS_cpu_cap.md`. Either:
- (a) raise the Programme S CPU cap from 130 to 155 core-h, so the full 3-checkpoint design runs with the fix; or
- (b) keep 130, run checkpoint 2 with the fix, and stop at the checkpoint-2 boundary labelled "reduced" (2 of 3 checkpoints); or
- (c) keep the checkpoint-1-only "reduced" verdict.

GPU stays within 12 GPU-h under all three options (projected ≈ 8.0). Nothing runs until the director or Plum answers.

## 10. CPU cap 155 core-h and the execution-environment change from checkpoint 2 (director 970793d8, 2026-12-29 04:00 CET)

**Decision:** option (a). The Programme S CPU cap rises from 130 to **155 core-h**, and stage 1 runs the full design (4 arms × 3 checkpoints × 2 seeds). GPU caps are unchanged: stage 1 ≤ 12 GPU-h.

**Execution environment.**
- **From checkpoint 2 on,** every search process runs with `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 LVR_CUDA_BLOCKING=1`. These are set in each run unit's `run.sh`.
- **Checkpoint 1 ran without them,** with the default thread pools and CUDA spin synchronisation.
- **Identity test (§9):** on training-split theorems, outputs were identical on all 366 searches common to both configurations (solved flags, proofs and Lean-call counts). CPU fell from 57.6 to 14.8 core-s per search at equal throughput.
- **Nothing else changes:** no arm, cap, seed, clock, tactic limit, panel or checkpoint changes. The change is to the execution environment only.

**Stop rule at the checkpoint-2 boundary** (outcome-blind; `chain3.sh`). Stop and report to the director if any of these holds:
- checkpoint 2's systemd-accounted CPU exceeds **30 core-h** (projection 23.4);
- the projected total exceeds **155 core-h**, where the projection counts checkpoint 3 at checkpoint 2's measured cost;
- projected stage-1 GPU exceeds 12 GPU-h.

**Accounting basis.**
- CPU, 98.1 core-h so far: 13.4 core-h before and around checkpoint 1 (stage 0, calibration, mechanics, smoke, CPU-fix test), plus 84.7 for checkpoint 1.
- GPU, 3.57 GPU-h so far: 0.9 pre-stage lock time, plus 2.37 for checkpoint 1, plus 0.30 for the CPU-fix test.

## 11. CPU cap 175 core-h; checkpoint 3 runs (director 7a1919e0)

**Cap.** The director raised the Programme S stage-1 CPU cap from 155 to **175 core-h**, on cost measurements only (early warning `notes_from_science/2026-12-29_progS_ck2_cpu_headsup.md`). The reason: with the fix working, checkpoint 2 costs about 20–25 core-s per search, because of real Lean REPL work on the dev panel, not the 14.8 measured on training-split theorems. GPU stays within 12 GPU-h.

**Settings unchanged:** 1 OMP/MKL thread, `LVR_CUDA_BLOCKING=1`, a fresh REPL per item, MemoryMax=96G, and every arm, cap, seed and clock.

**Mechanics.** Before checkpoint 3 starts, `pre3.sh`, run inside `ckpt.sh 3`:
- appends checkpoint 2's measured, systemd-accounted cost to this section and commits it;
- **stops** if the projected total (checkpoint 3 at checkpoint 2's cost) exceeds 175 core-h;
- **pauses** at the boundary if other load on swart leaves fewer than 32 of 128 cores free, and retries every 15 minutes;
- starts a monitor that **stops checkpoint 3** if it passes 40 core-h or the stage-1 total passes 175 core-h.

After a stop, the completed checkpoints are analysed and labelled "reduced". No outcomes are read for any of these decisions.

**Checkpoint-2 measured cost (recorded automatically by pre3.sh at 2026-12-29 06:32 CET, before checkpoint 3 starts):** checkpoint 2 used **34.49 core-h** (systemd-accounted). Stage-1 CPU used so far is 132.6 core-h; projected total with checkpoint 3 at checkpoint 2's cost is 167.0 core-h, against the 175 cap. Other load on swart at the boundary: about 3.2 of 128 cores busy. Checkpoint 3 starts.

**Checkpoint-2 exit-code artefact (Science error, no effect on data).** Checkpoint 2 completed normally: 8 of 8 runs had 710 of 710 searches, every unit succeeded, and the summary recorded ok = True at 34.49 core-h. `ckpt.sh` then exited with rc = 2, a bash syntax error after the summary step. The cause: I inserted the checkpoint-3 hook line into `ckpt.sh` while that script was still executing checkpoint 2, so bash read the shifted file. `chain4.sh` checked the boundary as specified and found no stop condition. `pre3.sh` recorded the checkpoint-2 cost above (projected total 167.0 ≤ 175; other load 3 of 128 cores busy), and checkpoint 3 started at 06:32. Lesson: never edit a running job script; put changes in a new file.
