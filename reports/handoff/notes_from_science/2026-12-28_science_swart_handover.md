# Science (swart) handover to the next Science thread

2026-12-28 23:17 CET. Science session b70fde15 was stopped by the owner. Its 30-minute check-in is cancelled. The director spawns the successor, which continues from here.

## State at the handover

- **Jobs:**
  - no Science jobs are running;
  - gpucoord is free with an empty queue;
  - tmux `lvr-jobs` has only its idle window.
- **Check-in:** none is scheduled. The successor sets one up if the director asks.
- **Last commits:** f400b96 (A/C1 preregistrations), 1285b74 (Programme S prereg), 3986eca (stage 0 and batched decoding), 48364ed (director 4b19657 applied).

## Work items

| item | status | next step |
|---|---|---|
| Pretrained evaluation aggregates (83fa1969, cc63eac) | 22 of 72 recorded (12 Valid and 10 Test, seed 41). R-LN-42M Test s1/s2 paused at 172 and 98 of 244. **PutnamBench dropped** (4b19657): 24 CSV rows `dropped`; partial aggregate 1,460 attempted / 0 verified | Record each new Zahedi cell (procedure below). **Email Plum at each complete wave**: wave 1 miniF2F is 24 cells. Record PutnamBench's final partial counts at Zahedi's stop boundary. After both seeds: per-architecture summaries with uncertainty and paired differences |
| Batched decoding (1da57b6) | **done**: `batched_decode_validation.md`; 1.36× (1.60× with graphs) at N = 16; P1 failed as frozen; 3.18 / 8 GPU-h | none; adoption is Plum's call |
| Follow-up A (8925c12, 0a1f986, 4b19657) | preregistered, plus Amendment 1 (Test extension, ≤ 150 CPU-h); Zahedi handoff delivered | analyse A results when Zahedi reports them (H1–H5, C3, discordant counts) |
| Follow-up C1 (moved to Euler, 4b19657) | preregistered, plus Amendment 1 (Euler: ≤ 80 GPU-h / 600 CPU core-h; parents re-scored on Euler); pool `c1_target_pool.jsonl` fixed | answer Prover-Euler's questions; analyse C1 when reported (pooled McNemar, student r2 vs control r2) |
| Programme S (1c66cb8, 1f5600a) | prereg frozen; **stage 0 done** (`stage0_measurements.md`, Plum emailed) | **stage-1 addendum** before any stage-1 search: pin the B2 5M B-samp checkpoints (paths + hashes), the Lean-call budget L, and a CPU projection (≈ 36 of 40 CPU core-h left). Then the AND/OR mode in `m4_search.py` (opt-in), the 50-theorem smoke stop rule, stage 1 (≤ 10 GPU-h), the stage-2 calibration and stage 2 (≤ 6 GPU-h) |
| Item D teacher-scaffold pilot (8925c12 §D) | not started | record the teacher's license and output-use terms first, then preregister (≤ 12 GPU-h, ≤ 30 CPU-h, ≤ 2,000 rewrites) |
| Lexer retrain, learning-rate ablation | postponed (0a1f986) | nothing |

## Evaluation recording procedure

1. Read Zahedi's `reports/track_d2/STATUS.md` on `origin/track-d2-zahedi`.
2. For each newly completed cell:
   - update its CSV row: python `csv`, `lineterminator='\n'`, unknown fields blank;
   - assert @1 ≤ @2 ≤ @4 ≤ @8 ≤ solved ≤ attempted = 244 and solved = verified + verification failures;
   - update the seed-41 (or seed-42) table row and the @k table;
   - update the header count;
   - append a Progress row quoting Zahedi.
3. Percentages for complete cells only. Never pool Valid and Test. A seed union appears only as the A/C3 restart portfolio.
4. Routine updates: `NO_EMAIL=1 scripts/lvr_update.sh`.
   - The script stops if the push is rejected, and then the email is skipped. Pull with rebase, push, and send any email by hand.

## Lessons from this session

- **OOM, 28 Dec 22:40.** The stage-0 Lean check reused one REPL per worker. Every file-prefix command re-imports Mathlib into a retained environment, so the REPLs reached about 85 GB each and the machine-wide OOM killer hit our user slice, including the session itself. No other user's process was killed (per atop).
  - **Rule:** use a fresh REPL per item, run parallel Lean jobs under `systemd-run --user --scope -p MemoryMax=96G`, smoke-test while watching RSS, and never run memory-heavy jobs during GPU timing windows.
- **Markers:** a tmux `cmd; touch DONE` marker is written even when the job was killed. Log and check the exit status instead.
- **Process:** PID 3236676 is the old paused session (dc3eb66b). It is left alone for the owner.
