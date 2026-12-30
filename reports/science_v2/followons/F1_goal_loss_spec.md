# F1: loss on goal text at 5M (Plum's hypothesis test), frozen spec

**Written 2026-12-30 20:00 CET, Science (swart), before any data.** Director request (january_recipe_decisions 08bdbc40). **This does not change the January loss**, which is tactic characters plus EOS. Exploratory and descriptive; dev data only.

## 1. Question

Our trainer puts loss on the tactic part only (`train_tacgen.py`: "[goal] SEP [tactic] EOS. Loss on the tactic part only"). Goal positions are about 87% of every sequence and receive no loss. Measured on the first 20,000 `mathlib_ds` train rows: mean goal 302 chars after the 1,200 cap, mean tactic 44.

**Hypothesis (Plum):** also predicting goal characters gives the model more learning signal per FLOP, which could improve tactic prediction.

**Counter-risk:** at iso-steps, averaging over all positions shrinks the tactic gradient's share about 7× and spends capacity on modelling goal text.

## 2. Arms (Programme D 5M recipe, fixed fp16 + GradScaler as in the depth ablation's Addendum 2; seeds 1 and 2)

| arm | loss | architecture |
|---|---|---|
| **B** (baseline) | mean CE over tactic chars + EOS (unchanged) | R-LN-inj r̄ = 3; D4 |
| **G-all** | mean CE over **all** goal + SEP + tactic + EOS positions, the standard LM objective | R-LN-inj r̄ = 3; D4 |
| **G-sum** | L_tac + L_goal: the baseline tactic term **unchanged**, plus a separate per-position mean over goal positions | R-LN-inj r̄ = 3 only |

- **G-sum separates "extra signal" from "down-weighted tactic gradient":** its tactic term matches B exactly.
- **Iso-steps:** 30,000 steps, batch 64, the same data order and depth draws as B. Only the loss mask changes.
- **Implementation:** an opt-in spec key `goal_loss` ∈ {none, all, sum}. The default `none` must be bit-identical to the current trainer at a fixed seed (unit check, as for `noise_sigma`).
  - Goal truncation to the last 1,200 chars is unchanged. The first kept goal char is not predicted.
  - If a copy or pointer path is active for tactic tokens, it is unchanged. Goal positions use plain next-char CE.

## 3. Readouts (stated before data)

**Primary:** tactic-only dev NLL per character at r = 3 (`pd_depth.py`, the trainer's 2,000-example dev subsample). This is the identical quantity for every arm.

**Secondary:**
- greedy exact match on 200 dev goals;
- for R, the tactic-only NLL sweep at r ∈ {1, 2, 3, 4, 6, 8};
- the goal-only dev NLL of the G arms, descriptive;
- tokens/s and GPU-h per arm.

**Supervised positions per FLOP (note):** forward and backward FLOPs per step are about the same in all arms, since the loss mask only changes which logits enter the loss. G-all and G-sum supervise about 7–8× more positions per FLOP. Report the ratio from the data, i.e. mean supervised positions per step per arm.

**Decision rules** (per architecture). The 0.005 threshold matches the depth ablation and Pilot D's guard. Pilot D's r = 3 seed spread is about 0.0007 nats/char for INJ.
- **"Goal loss helps"** if G-all or G-sum has tactic-only dev NLL below B by **more than 0.005 in both seeds**.
- **"Goal loss hurts"** if it is above B by more than 0.005 in both seeds.
- **Otherwise "no detectable difference"**, reported with the per-seed differences.
- If **G-sum helps and G-all does not**, the reading is "extra signal helps but must not dilute the tactic term".
- **No search.** If "helps" holds for R-LN-inj, Science proposes a dev-panel verified-search check under a separate approval, because NLL has twice been a poor proxy for search (Pilot 1, Probe 1).

## 4. Cost and cap

- **Runs:** R: 3 arms × 2 seeds × about 0.95 GPU-h = 5.7. D4: 2 arms × 2 seeds × about 0.5 = 2.0. NLL sweeps about 0.2. **Total about 7.9 GPU-h.**
- **Cap: ≤ 10 GPU-h, ≤ 15 core-h.**
- **Stop rules:** a non-finite loss, or a scaler collapse (more than 1% skipped steps), is a result: one lr-half rerun, as in A2.
