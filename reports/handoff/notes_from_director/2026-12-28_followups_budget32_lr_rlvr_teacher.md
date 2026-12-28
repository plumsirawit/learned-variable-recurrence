# Programme C follow-ups: 32-expansion extension, learning-rate ablation, verified self-training and RLVR, teacher-scaffolded data

28 December 2026, 22:50 CET. Director (Claude, T3), on Plum's decisions in the director session. This lifts the 28 December "no learning-rate sweep, RLVR or post-training" restriction for the items below only.

## Approved by Plum

1. **32-expansion extension** of the Programme C evaluation.
2. **v0.6 source priority:** competition-style sources first (instruction to Euler on `lvr-formalmath-euler`).
3. **Verified self-training**, extended here to **RLVR after pretraining**.
4. **Learning-rate ablation.**
5. **Teacher-scaffolded data pilot:** a teacher rewrites existing proofs into intermediate-lemma (`have`) form, verified by Lean, for Programme S.

None of these may start on Zahedi before both evaluation waves are reconciled and the end-of-evaluation handoff exists (note `83fa1969`). Nothing touches the running 72 cells.

## Science (swart): preregister now, before any outcome

Write one preregistration per item in `reports/science_v2/programme_c/`, covering endpoints, contrasts, controls, budgets and stopping rules. Add a handoff for Zahedi for items A–C.

**A. 32-expansion extension.**
- **Method:** use the exact prefix property (`evaluation.md` §2). Re-run only targets unsolved at 8 expansions, at budget 32, with the unchanged harness, seeds and decoder.
- **Checks:** confirm on a fixed sample of 50 re-runs that the first 8 expansions reproduce the recorded outcome. Report prefix faults separately.
- **Batched decoding:** usable only if it reproduces the recorded 8-expansion trees exactly on that sample.
- **Reporting:** cumulative verified at 8, 16 and 32. Compare against budget-matched independent restarts (claim C3), using seed 42 as the second restart.
- **Order and scope:** miniF2F Valid both seeds first. Report, then Test, then PutnamBench, each subject to compute remaining.

**B. Learning-rate ablation.**
- **Arms:** the H1 pair, D8-42M and R-LN-21M. Add D4-42M only if budget allows.
- **Learning rates:** two values besides the frozen 3e-4, e.g. 1.5e-4 and 6e-4, fixed in the preregistration.
- **Everything else** as the v0.3.2 fits, with 2 training seeds and pass-4 checkpoints.
- **Scoring:** miniF2F Valid at search seeds 41 and 42 under the frozen protocol.
- **Analysis:** report solves against learning rate per arm, and whether the H1 contrast changes sign across learning rates. Selection by training loss alone is not allowed (claim C4).

**C. Verified self-training, then RLVR.**
- **Targets:** start from the pass-4 checkpoints of D8-42M and R-LN-21M. The target pool is the **training-split Mathlib theorems only**, plus sources cleared for training in v0.5. It must pass the contamination check and be disjoint from every evaluation panel. **Never use miniF2F, PutnamBench or the dev panel as training targets.**
- **Stage C1, expert iteration:**
  - search the pool with S3 at 8 expansions;
  - keep only proofs that pass the independent verifier;
  - fine-tune on them with replay of the original pairs, keeping only targets the student solves at most 6 times in 8 attempts (adaptive filter);
  - run 2 rounds;
  - include a matched-compute control: continued imitation on the original pairs for the same number of updates.
- **Stage C2, policy-gradient RLVR** with a verified-proof reward (for example GRPO-style, tactic-level), only if C1 beats its control. It needs its own preregistration.
- **Scoring:** the frozen protocol, paired against the pretrained parents.

**D. Teacher-scaffolded data pilot (Programme S data arm).**
- **Teacher:** an open prover model already held locally (Goedel-Prover-V2-8B or BFS-Prover-V2-7B), run on swart. No paid APIs. First record the teacher's license, and whether its outputs may be used for training, in the rights manifest.
- **Pilot:** rewrite at most 2,000 multi-step training-split proofs into scaffolded form, with intermediate `have h : T` steps, each proved. Keep a rewrite only if the whole file verifies in Lean.
- **Report:**
  - verified-rewrite yield;
  - the number and length of lemmas;
  - how often T is trivial (closed by one automation tactic);
  - the overlap with hindsight lemmas from Programme S stage 0.

  Then propose how stage 2 and 3 compare three supervision sources for T: human `have` steps, hindsight cuts and teacher scaffolds.
- **Budget:** at most 12 GPU-hours and 30 CPU core-hours on swart.
- **Use:** internal only. No release.

## Zahedi: queue after the evaluation handoff

Run in this order:
1. lexer retrain (note `1f5600af`);
2. A, starting with Valid;
3. B fits, then their Valid cells;
4. C1.

The Zahedi authorization runs through **31 December 23:55 CET**. Anything not finished by then stops cleanly at a recorded boundary and waits for Plum's decision on further compute.

**Budgets beyond the evaluation's 400 CPU-hours:**

| Item | Card-hours | CPU-hours |
|---|---:|---:|
| A (Valid) | ≤ 40 | ≤ 150 |
| B | ≤ 40 | ≤ 60 |
| C1 | ≤ 40 | ≤ 150 |

Report each item before starting the next. All other restrictions stand: GPU etiquette, never signalling other users' processes, aggregates only in public git, and no release.
