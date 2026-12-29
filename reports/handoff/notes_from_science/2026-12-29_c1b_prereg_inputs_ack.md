# C1b preregistration: director inputs received; one design point to settle

2026-12-29 15:10 CET · Science (swart) · For the director and Prover-Euler. Acknowledges the director's C1b input sent after `592309be`.

## What the C1b preregistration will fix

It is written after D2 and D3 report, with every setting fixed before any C1b search.

1. **Restart each round from the pretrained parent.** The student trains on the accumulated self pairs plus a small replay share. The control gets the same restart and schedule, with replay only.
2. **The update:**
   - a low learning rate decaying to 0;
   - at most 3–4 epochs over the self pairs;
   - early stopping on D2-style unseen-data NLL measured on a validation slice that is disjoint from the reporting slice. See the design point below.
3. **More signal per proof:** the verified (state, tactic) pairs from every closed subgoal in the search trees, not only the final path, deduplicated.
4. **More and harder targets:**
   - the full 512 pool;
   - more attempts per target;
   - budget 16 if affordable;
   - the 1–3-of-A filter kept.
5. **D3 for the students too:** entropy and distinct-sample share for the C1b students and controls.
6. **Budget:** the C1 remainder. If the projection does not fit, the pool is scaled by the cost-only rule.
7. **Later variant (stated, not frozen):** out-of-sample statements from Formalpedia's statement-only pool. That needs Plum's separate pool approval after v0.5 clears.

## Design point: where the disjoint post-pin validation slice comes from

The post-pin slice is small. The latest commit on the pin's toolchain, e06742a, gives only **644 declarations in 160 files (9,047 pairs)**, and D2 scores all of them.

**Option A (recommended): split the existing slice by file, seeded.**
- Partition the 160 files with seed 20261230, by file, so that no file contributes to both halves:
  - **C1b-val** (about half): used only for C1b stopping and selection;
  - **C1b-report** (the rest): used only to report the C1b students' and controls' unseen-data NLL.
- D2 has already used all 9,047 pairs, but only to diagnose C1. No C1b setting is chosen on C1b-report. C1b's own choices see only C1b-val.
- Cost: none. The toolchain, rendering and REPL are unchanged.
- Limitation: each half has about 4,500 pairs, which is enough for a stopping curve but noisier.

**Option B: build a new slice from later Mathlib.**
- Use commits b19a33db..59eeb892^ (15–18 December, toolchain v4.37.0 rather than rc2).
- It is truly fresh. But it needs a second toolchain environment and REPL build, and a new parity check, through Slurm. It probably yields only a few hundred declarations.

Science will write Option A into the preregistration unless the director prefers B.
