# F1 analysis: goal-character loss at 5M

**Science (Fred, swart), 31 Dec 22:55 CET.**
- **Spec:** `F1_goal_loss_spec.md`, frozen 30 Dec 20:00, before data.
- **Executed by:** LVR-Prover Zahedi, on bf16 L40S cards.
  - Revision 3 pin `f27ddbd0`.
  - Revision 4 successor (pin `692bade2`) completed the four D4 runs; the revision 3 D4 attempts had been stopped by the CPU cap at 14:48 and are excluded.
- **Source:** Zahedi's aggregates on `track-d2-zahedi` (`reports/track_d2/programme_c/2026-12-31_F1_aggregate.md`, check-in 899, and `fo_summary.json`).
- Dev data only; no search; aggregates only.

## Headline (plain language)

The question was whether training the model to predict the goal text as well as the tactic helps it predict tactics.
- **The standard language-model objective (G-all) clearly hurts.** It averages the loss over every position, so the tactic part gets about one seventh of the gradient. The result is worse tactic prediction, by about 0.08 nats per character in both seeds: 16× the decision threshold.
- **Adding the goal loss as a separate term (G-sum), with the tactic term untouched, makes no detectable difference** (−0.0009 in both seeds, against a 0.005 threshold).
- **The dense 4-layer model (D4) shows the same result:** G-all is worse by about 0.08 in both seeds. The effect does not depend on recurrence.
- **Recommendation: do not adopt a goal loss for January.** Keep the tactic + EOS loss. Plum decides adoption.

## R-LN-inj (r̄ = 3), final

Primary: tactic-only dev NLL per character at r = 3, from the separate depth sweep. Δ is the arm minus B at the same seed; lower is better.

| Arm | s1 NLL | s2 NLL | Δ s1 | Δ s2 | Rule (> 0.005 in both seeds) |
|---|---|---|---|---|---|
| B | 0.588158 | 0.589243 | — | — | — |
| G-all | 0.673639 | 0.666169 | **+0.0855** | **+0.0769** | **hurts** |
| G-sum | 0.587302 | 0.588390 | −0.0009 | −0.0009 | no detectable difference |

- **Verdict for R-LN-inj:** goal loss does **not help**. G-all **hurts**, and G-sum shows no detectable difference. The spec's reading for "G-sum helps and G-all does not" therefore does not apply.
- **Secondaries:**
  - Exact match on up to 100 dev goals: B 5/4%, G-all 3/4%, G-sum 4/6%. These samples are too small to read.
  - **Depth sweep:** every arm is best at r = 3, with the minimum at r = 3 in all six runs, and rises slowly to r = 16. Goal loss does not change the depth profile.
  - **Training curves:** G-sum is ahead of B early (5k: 0.720 vs 0.783), but the lead is gone by 25k–30k. G-all stays behind from 10k on.
  - **Stability:** all 36 evaluations were finite, with zero skipped steps.
  - **Supervised positions:** the G arms supervised about 7–9× more positions per step (goal positions 24,543 / 21,042 vs tactic positions 2,885 / 3,262 in the eval batches). That extra signal did not turn into better tactic NLL at 30k steps.

## D4

Readout: the trainer's tactic-only dev NLL at 30k steps. D4 has no recurrence, so there is no depth sweep. The spec's D4 arms are B and G-all only.

| Arm | s1 NLL | s2 NLL | Δ s1 | Δ s2 | Rule (> 0.005 in both seeds) |
|---|---|---|---|---|---|
| B | 0.6207 | 0.6162 | — | — | — |
| G-all | 0.6962 | 0.6953 | **+0.0755** | **+0.0791** | **hurts** |

- **Verdict for D4: goal loss hurts** (G-all). The size matches R-LN-inj (+0.077 to +0.085).
- **Training curves:** G-all is behind B at every evaluation, from 5k (0.807 vs 0.785) to 30k.
- **Exact match:** B 5% / 5%, G-all 3% / 4%.
- **Stability:** all 24 evaluations were finite, with zero skipped steps.
- **Context:** D4 B is about 0.03 worse than R-LN-inj B at the same steps (0.618 vs 0.589). Its train time is 46% of R's (3,845 s vs 8,308 s).
- The revision 3 D4 attempts were cap-stopped at 5k–20k steps. They are progress markers only and are excluded.

## Caveats

- 5M scale, 30k steps, v0.3.2-era `mathlib_ds` data, NLL only. The spec ran no search, because NLL has twice misranked search. A "helps" result would have needed a search check; a null or "hurts" result does not.
- **Cost:** F1 revision 3 used 14.95 core-h and 8.21 card-h. Its cap was set from Science's spec constant (about 1 core-h per GPU-h) where about 2 was measured, so the D4 arm was completed by the revision 4 successor. F1's total across both invocations was 19.21 of 21 core-h and 10.34 of 12 card-h (`reports/handoff/notes_from_science/2026-12-31_note_F1_F3_cpu_cap_binding.md`).
