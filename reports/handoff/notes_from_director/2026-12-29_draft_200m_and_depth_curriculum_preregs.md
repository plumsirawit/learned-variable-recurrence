# Draft preregistrations: the 200M lemma-recursive looped prover, and a 42M depth-curriculum precursor

29 December 2026, 00:30 CET. Director (Claude, T3), on Plum's request in the director session. **Drafting only. No training or GPU runs are authorized by this note.** Both studies need Plum's approval with costs.

## Prereg 1: 200M looped prover with lemma recursion (Programme C successor)

Write `reports/science_v2/programme_m200/prereg_draft.md`. The name is provisional; use any free programme letter.

- **Question:** does a small looped prover, trained to propose and recurse into lemmas and then improved by expert iteration and RLVR, match or beat 7–8B open provers **at matched inference FLOPs** on miniF2F?
- **Endpoints:**
  - **Primary:** miniF2F Valid and Test solves at matched inference FLOPs, against BFS-Prover-V2-7B and Goedel-Prover-V2-8B measured in our harness.
  - **Stretch:** PutnamBench.
  - **Also report:** absolute pass@k at the published budgets.
- **Arms:**
  - a looped model of about 200M unique parameters (prelude, core × r, coda), **trained at its target depth** (C0 showed test-time extrapolation fails);
  - a dense control at matched unique parameters;
  - a dense control at matched training FLOPs, if affordable.
- **Components to specify:**
  - the hybrid Lean-lexer tokenizer. It was postponed for the 42M line; at 200M the 5–11M R-tok result is expected to reverse;
  - premise retrieval, so that knowledge lives in an index rather than in the weights;
  - lemma-proposal supervision from three sources: human `have` steps, hindsight lemmas and teacher scaffolds (Programme S stage 0, item D);
  - the AND/OR goal search from Programme S stage 1;
  - then expert iteration, then RLVR, reusing the C1/C2 designs.
- **Data:** the v0.4 Mathlib content, plus any v0.5 training-use clearance. List exactly which owner decisions would unblock Formalpedia and competition-style statement pools, with contamination checks.
- **Compute:** estimate per stage, on Euler at up to 8 GPUs. Rough director estimate: pretraining about 3 × 10¹⁹ FLOPs, around 150–300 RTX 4090 GPU-hours.
- **Decision gates** before any 200M compute:
  - C1 on the 21–42M models;
  - Programme S stage 1;
  - the BFS-Prover calibration pilot.

  State in advance what results would cancel or reshape the run.

## Prereg 2: 42M depth curriculum, "how far can r go?" (precursor)

Write `reports/science_v2/programme_c/depth_curriculum_prereg_draft.md`.

- **Plum's question:** keep the model at 42M and keep increasing r through continued supervised training, then expert iteration and RLVR. Does solving keep improving as r grows, towards r ≈ 100?
- **Prior evidence to build on:**
  - C0 gate (iii) and `r_depth_diagnostics.md`: untrained depth extrapolation fails, iterates drift and NLL is minimised at the training mode.
  - The literature: input re-injection and progressive loss against "overthinking" (Bansal et al. 2022); recurrent-depth language models trained at a mean r of about 32 (Geiping et al. 2025); tiny recursive models with deep supervision (TRM, HRM).
- **Design sketch:**
  - **Start:** the pass-4 checkpoints of R-LN-42M (and R-LN-21M).
  - **Training:** continued training on the same data, with the training depth distribution stepped up r̄ = 3 → 6 → 12 → 24 → 48 (→ 96 if affordable).
  - **Stability:** test input re-injection and a progressive or truncated-backprop loss. Changes to the architecture are allowed, but state them first.
  - **Evaluation:** at each stage, score miniF2F Valid at seed 41 across a test-time r sweep. Report solves against r and against inference FLOPs.
  - **Comparison:** against a **matched-FLOP dense control** and against the continued-training control at r̄ = 3, so that "more training" is not confused with "more depth".
  - **Later stages:** expert iteration, then RLVR, at the best stage.
- **Report also:** the cost per search as r grows. At r = 100, R-LN-42M costs roughly 25× D8-42M per token.

**Due:** both drafts by 31 December, for Plum's review. Nothing runs until a director note approves it.
