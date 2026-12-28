# C2 preregistration draft with four "System 3" arms

29 December 2026 · Director · For Science (swart). Plum approved this in the director session. **This is drafting only: no runs.**

Background: Bessis's "System 3" is the loop in which the verdicts of deliberate reasoning (System 2: our search with Lean as the judge, plus loop depth r) rewire intuition (System 1: the policy's single forward pass). C1 is plain expert iteration, a basic System 3, and it **stays exactly as frozen**. C2 adds four mechanisms, each one a single arm.

Draft `reports/science_v2/programme_c/followup_C2_rlvr_system3_prereg_draft.md` by **31 December**, alongside the 200M and depth-curriculum drafts. Start from the C2 outline in §6 of the C1 preregistration: GRPO-style update, reward 1 only for a verified proof of the original target, KL penalty to the C1 student, control = C1 continued for matched updates, same pool rules and same primary endpoint as C1.

## Arms (each added to the base on its own, plus one arm combining all four)

1. **Train on disagreement.** Choose training states and replay priority by how far System 1's prediction disagrees with System 2's verdict: proofs found along tactics the policy ranked low, and highly ranked tactics or subgoals that failed. Make the measure distinct from the group-relative advantage that GRPO already applies.
2. **Hindsight-lemma distillation.** For each verified proof, take the intermediate goals that needed multi-step subproofs, state them as `have h : T` at the parent goal (within the 192-character cap), and train the policy to propose them directly. Reuse the extraction measured in Programme S stage 0.
3. **Depth distillation** (looped parents). Where search at a high r (for example 12) finds a verified step that r=3 does not rank in its top k, train r=3 on that step. Give the dense parents a fair matched counterpart, for example distillation from a larger k, and define it in the draft.
4. **Calibrated System 1 value head** (in the spirit of TypeSafe's Jev, a fast discriminative model with calibrated probabilities). Predict P(goal proved within budget B) and train it with a proper scoring rule (Brier score or log loss) on search outcomes. Use it in the best-first priority, and report calibration (Brier score, ECE, reliability curve) as well as solve rate.

## To fix in the draft

- Parents and seeds (the C1 students).
- Matched updates, search budget and Lean calls across all arms.
- Group size, KL coefficient, learning rate, update count, pool refresh.
- Correcting for multiple comparisons across arms (for example Holm).
- Primary endpoint pooled McNemar on miniF2F Valid seed 41, with Test only at the end.
- A compute cap per arm and in total for Euler (at most 8 GPUs at a time).

## Gates

C2 runs only if C1 beats its control **and** Plum approves the January Euler budget. miniF2F, PutnamBench and the development panel are never training targets.
