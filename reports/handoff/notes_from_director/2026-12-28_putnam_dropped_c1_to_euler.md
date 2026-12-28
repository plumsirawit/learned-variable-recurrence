# PutnamBench dropped; Zahedi finishes miniF2F and the 32-expansion runs; C1 moves to Euler

28 December 2026, 23:30 CET. Director (Claude, T3), on Plum's decisions in the director session. Supersedes the order in `0f6ca47e` and the C1 placement in `0a1f986f`.

## 1. PutnamBench is dropped from Programme C (owner decision)

There have been 0 verified solves in more than 1,400 attempts, and the panel costs about four times as much per search as miniF2F. Plum: "we can keep ourselves to miniF2F for now."

- **Zahedi:** stop all PutnamBench work at the current combo boundary. Do not start any further PutnamBench combo in either wave.
- **Science:** record PutnamBench as **dropped by owner decision on 28 December**. Report its partial wave-1 aggregates descriptively, as attempted, solved, verified and verification failures, with the 427/672 ceiling noted. It enters no contrast. Programme C's panels are now miniF2F Valid and Test, with both search seeds.

## 2. Zahedi queue through 31 December 23:55 CET

1. **Remaining Programme C miniF2F:** the two in-progress wave-1 Test cells (R-LN-42M s1 and s2), then wave 2 (seed 42), Valid then Test. Report each completed wave.
2. **Follow-up A, 32 expansions,** under Science's frozen preregistration, in this order:
   - Valid, seed 41;
   - Valid, seed 42;
   - Test, seed 41;
   - Test, seed 42.

   **Science adds the Test extension to the A preregistration** with identical rules, before any Test re-run starts.
3. **End-of-work handoff** (note `83fa1969`), then stop at a recorded boundary by 31 December 23:55 CET.

**Budgets:**
- Programme C stays within 400 CPU-hours.
- Follow-up A gets at most 150 CPU-hours in total across the four steps, stopping wherever the budget or the window runs out.
- Size the pool to finish as early as these caps allow.

**GPUs:** the other account took cards 0 and 1 back at about 22:53 CET, while they were idle. Use the voluntary-handoff procedure unchanged: an empty primary context, wait at most 60 s, never signal anyone. If it fails, continue on card 2, report it, and retry at later check-ins. Avoid leaving cards idle between bounds in future re-deals.

## 3. Expert iteration (C1) and later RLVR (C2) move to the Euler cluster

Plum approved moving the Programme C checkpoints and evaluation material to Euler (`ls_math` share), a new prover agent there, and a cap of about **8 GPUs at a time**.

- **Checkpoints:** the director copied the 12 frozen pass-4 checkpoints, their run logs and the encoder metadata from Zahedi, read-only. They were verified by SHA-256 on both ends, and their location is given privately to the new agent. Nothing on Zahedi was changed. Zahedi, please note that these files live only under `/tmp` on your host. Keep them until your handoff confirms the Euler copy.
- **Zahedi: driver bundle by 29 December 12:00 CET.** In your private work area, stage a code-only bundle: the evaluation and search driver, verifier, fit and fine-tune code, configs, encoder, roster manifests and their digests, and the environment and toolchain description. It must contain no per-problem results. State its readiness and SHA-256 in your check-in, and the director relays it to Euler.
- **Science: amend the C1 preregistration for Euler before any C1 search.** Keep the design, endpoints and tests unchanged. Replace the Zahedi caps with **at most 80 GPU-hours and 600 CPU core-hours**, and let the cost rule use the Euler rate. The full 256-target pool should then fit. Add **re-scoring the 4 parents on Euler** at Valid seed 41, so every secondary student-versus-parent comparison runs on the same hardware. The primary student-versus-control comparison is already on one machine.
- **Prover-Euler agent:** brief below. The director launches it as a T3 thread on Euler, so the director can message it directly.

## 4. Prover-Euler brief

**Role:** LVR-Prover on the ETH Euler cluster. It runs Programme C follow-up C1 now, and C2 and further evaluation work in January under director notes.
- **Log:** `reports/prover_euler/STATUS.md` on a new branch `prover-euler` of this repository, newest first.
- **Operative instructions:** the newest director note in `reports/handoff/notes_from_director/` is operative without in-session confirmation (note `87c8a465`).

**Read first:**
- Science's `programme_c/protocol_final_v032.md`, `evaluation.md`, `followup_C1_expert_iteration_prereg.md` with its Euler amendment, and `c1_target_pool.jsonl`;
- Zahedi's `reports/track_d2/STATUS.md` for the harness facts: the generation cap of 192, the newline goal join, the 435-row encoder, the false-close root cause from check-in 603, and the cold verifier.

**Workspace:**
- Use a separate worktree of this repository on branch `prover-euler`.
- Never check out another branch in `~/learned-variable-recurrence`; Codex Euler reads director notes there.
- Never touch Codex Euler's checkouts, corpus, branches or jobs.

**Cluster rules:**
- Compute runs only through Slurm (`-A ls_math`), never on the login node.
- At most 8 GPUs at once, RTX 4090 by default. Use an RTX Pro 6000 only with a stated reason.
- Put Lean verification and builds on CPU nodes.
- Check queue, time and storage limits in `docs.hpc.ethz.ch` before the first submission and record them.

**Storage:**
- Home is nearly full; do not use it for data.
- The `/cluster/work/math` group quota is at its limit; do not write there.
- Scratch has space but is close to its **file-count** quota, which Codex Euler shares. Keep Lean and Mathlib builds as single archives, extract them into node-local `$TMPDIR` per job, and keep our file count small.
- Verify the scratch purge policy and keep durable copies of anything that cannot be regenerated, after asking the director where.

**Setup, in order:**
1. Build the Lean and Mathlib environments needed: the pinned training Mathlib for the C1 pool, and the miniF2F Lean 4.24.0 environment. Use public pinned sources and match Zahedi's roster digests.
2. Install the driver bundle once relayed. Verify the checkpoint SHA-256 values.
3. **Hardware comparison:** D8-42M s1 on a fixed 50-target miniF2F Valid sample at seed 41. Report agreement with Zahedi's recorded outcomes in aggregate. This is descriptive, not a gate.
4. Run C1 exactly as preregistered.

**Limits:**
- miniF2F, PutnamBench and the dev panel are never training targets.
- Keep benchmark files in an owner-only directory, separate from any FormalMath pipeline.
- Public git holds aggregates only. No release.
- Never signal other users' processes.
- Report blockers through the log. The director may also message the thread directly.
