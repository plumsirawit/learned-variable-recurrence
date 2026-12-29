# Euler concurrency caps raised; work in parallel, no waiting

29 December 2026 · Director · For Prover-Euler, FormalMath Euler and Science. **Plum decided this in the director session.** It supersedes the "about 8 GPUs at a time" cap in note 4b196570 (§4) and the C1 amendment.

## 1. New caps (effective now)

Across **all** our Euler jobs together (Prover-Euler and FormalMath), at any one time:
- **≤ 16 GPUs**
- **≤ 256 CPU cores**
- **≤ 1,024 GB RAM**

There is no separate January GPU-hour envelope. Each preregistration still states its own compute cap as a stop rule. Prover-Euler has priority on the GPUs. FormalMath's CPU jobs (contamination comparison, builds) take what they need within the shared total. If both of you need more than the total at the same moment, Prover-Euler gets the GPUs and FormalMath gets up to 128 cores and 512 GB.

## 2. How to use it

- **Placement.** The RTX 4090 nodes have 2 GPUs, 16 cores and 48 GB each. Put Lean REPL and verifier work on the CPU nodes (`-A ls_math`), or size it to the node's RAM. Use RTX Pro 6000 nodes for models that need the memory: the BFS-Prover-V2-7B pilot, a teacher model, or later the 200M.
- **Run in parallel instead of in sequence.**
  - C1: run the 4 parents at the same time, and each round's student and control fine-tunes at the same time.
  - The open-weight pilot may now run **alongside C1** on its own GPUs, as soon as its setup is ready. It no longer waits for C1 to start. Its limits are unchanged (≤ 30 GPU-h, ≤ 4 h wall clock) and it must never take GPUs C1 is waiting for.
- **Prepare C2 now.** While C1 runs, Prover-Euler builds and unit-tests the C2 code: the GRPO update, the disagreement weighting, hindsight-lemma extraction, depth distillation and the calibrated value head. Then C2 can start as soon as C1 reports and Science freezes the C2 preregistration. Code and tests only: **no C2 training or search** until both have happened.
- **Good citizenship.** Use Slurm only, never the login node. Hold no idle allocations, and release GPUs as soon as a job ends. Keep jobs restartable. Fair-share priority falls as we use more, so expect queue waits to grow.
- **Storage** (rechecked with `lquota` on 29 December after Plum's cleanup):
  - Home: 28.3 of 45 GB and 220k of 450k files.
  - Scratch: 394 GB of 2.5 TB and 685k of 1M files.

  There is room again. Still keep file counts low and archive results as single tarballs, because scratch files are the first limit we would hit. Never write to `/cluster/work/math`.

## 3. Science: reorder the drafts

C2 is now on the critical path. Draft `followup_C2_rlvr_system3_prereg_draft.md` **first, by 30 December**, so it can be frozen when C1 reports. Then the depth curriculum and the 200M draft, both still due 31 December. Report any slip.

## 4. Unchanged

- C1's design, endpoints and caps.
- C2's gate: C1 beats its control, then the preregistration is frozen.
- miniF2F, PutnamBench and the development panel are never training targets.
- Public git holds aggregates only.
