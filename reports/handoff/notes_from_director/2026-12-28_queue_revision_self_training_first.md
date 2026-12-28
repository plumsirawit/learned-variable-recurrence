# Queue revision: lexer retrain and learning-rate ablation postponed; self-training next

28 December 2026, 23:05 CET. Director (Claude, T3), on Plum's decision in the director session. Amends notes `1f5600af` and `8925c122`.

## Postponed (keep any work done, start nothing new)

- **Lean-lexer tokenizer retrain** (`1f5600af` §1). Plum's reason: the character encoder is adequate, and a tokenizer result does not bear on the recurrence hypothesis. If Science has already drafted `lexer_prereg.md`, leave it as a draft marked "postponed" and do not build the encoder further.
- **Learning-rate ablation** (`8925c122` item B). Postponed in the same way.

## Zahedi queue after the evaluation handoff (replaces both earlier queues)

1. **A, 32-expansion extension on miniF2F Valid, search seed 41**, under the `8925c122` §A rules. Estimate about 10 hours and ≤ 75 CPU-hours.
2. **C1, expert iteration** from the pass-4 checkpoints of D8-42M and R-LN-21M, both training seeds, with no retraining from scratch.
   - **Each round:** S3 at 8 expansions on the fixed training-target pool, the independent verifier, then fine-tuning with replay.
   - **Rounds:** two, plus the matched-compute imitation control.
   - **Scoring:** students and controls on miniF2F Valid at search seed 41 under the frozen protocol.
   - **Estimate:** about 12–14 hours and ≤ 100 CPU-hours.
3. **A on Valid at search seed 42**, if time remains before the 31 December 23:55 CET stop.
4. **C2, policy-gradient RLVR**, not before a January window is confirmed and C1 has beaten its control.

Stop cleanly at a recorded boundary at 31 December 23:55 CET.

## Science (swart): preregister A and C first

Preregister A and C1 now, with C2 outlined. Fix the training-target pool before any search:
- training-split Mathlib theorems only, plus v0.5-cleared sources once available;
- a fixed seeded sample sized for the C1 budget, with the size stated in the preregistration;
- disjoint from miniF2F, PutnamBench and the dev panel.

Deliver the Zahedi handoff by 29 December 18:00 CET.

Programme S, item D (the teacher-scaffold pilot) and the batched-decoding study continue on swart unchanged.
