# Programme S stage 2: synthetic mechanism test (report). Label: **synthetic**

29 December 2026 · Science (swart).

**Sources:**
- design and rules: `stage2_addendum.md`, frozen at `2796c55e` before any GPU run, with calibration recorded at `4ac96ac5`;
- prereg §3;
- code: `scripts/ps2_*.py`;
- aggregates: `stage2_analysis.json`. Per-item records stay in `/tmp/lvr-spongn/programme_s/stage2/`.

## Verdict

**S2a (recurrence) NOT SUPPORTED. S2b (hypernetwork E) NOT SUPPORTED.** Both fail the frozen rule "s1's gain does not exceed s1-shuffled". Real procedure boundaries with stated intermediate words score *below* randomly placed ones in every architecture. Neither interaction interval against the primary D8 excludes 0.

| contrast | I = (X·s1 − X·s0) − (D·s1 − D·s0), points | 90% t (df 2) | per seed | slope over k | X·s1 vs X·s1sh (endpoint) | verdict |
|---|---:|---|---|---:|---|---|
| **R-LN vs D8 (primary)** | +7.1 | [−3.8, +18.1] | +10.4, −0.3, +11.4 | +3.2 | 5.1 vs 18.5 | **not supported** |
| E vs D8 (primary) | +1.6 | [−4.9, +8.0] | +2.4, +4.9, −2.6 | +1.2 | 6.4 vs 16.4 | **not supported** |
| R-LN vs D4 (secondary) | +8.2 | [+5.5, +10.8] | +7.3, +7.3, +10.0 | +3.0 | 5.1 vs 18.5 | not supported (s1 ≤ s1sh) |
| E vs D4 (secondary) | +2.6 | [−12.1, +17.3] | −0.7, +12.5, −4.0 | +0.9 | 6.4 vs 16.4 | not supported |

**The positive interactions do not mean recurrence uses structure better.** They arise because R-LN's flat-trace baseline (s0) is lower, while every architecture's s1 sits at about 5–7%. The interaction measures how much less R-LN loses, not a gain.

## Verified success by category (mean of 3 seeds, %; endpoint = mean of k2unseen..k6)

| cell | k1 | k2seen | k2unseen | k3 | k4 | k5 | k6 | **endpoint** |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| D8 s0 | 100.0 | 99.5 | 92.9 | 80.7 | 68.2 | 51.4 | 47.7 | **68.2** |
| D8 s1 | 99.9 | 59.1 | 26.1 | 6.1 | 1.5 | 1.5 | 0.5 | **7.1** |
| D8 s1sh | 99.8 | 14.1 | 24.7 | 14.1 | 13.9 | 11.3 | 12.9 | **15.4** |
| D4 s0 | 100.0 | 99.4 | 92.1 | 78.7 | 66.6 | 52.3 | 49.5 | **67.8** |
| D4 s1 | 100.0 | 56.9 | 21.3 | 4.7 | 1.3 | 1.1 | 0.3 | **5.7** |
| D4 s1sh | 100.0 | 17.3 | 27.7 | 17.4 | 14.8 | 14.0 | 14.4 | **17.7** |
| R-LN s0 | 99.9 | 98.3 | 87.3 | 73.5 | 55.8 | 40.9 | 37.6 | **59.0** |
| R-LN s1 | 100.0 | 58.0 | 16.4 | 5.7 | 1.9 | 1.2 | 0.5 | **5.1** |
| R-LN s1sh | 99.7 | 13.1 | 27.0 | 16.7 | 16.8 | 15.2 | 16.6 | **18.5** |
| E s0 | 100.0 | 99.7 | 91.9 | 78.5 | 64.3 | 48.5 | 46.1 | **65.9** |
| E s1 | 100.0 | 60.2 | 21.1 | 6.7 | 1.8 | 1.5 | 0.7 | **6.4** |
| E s1sh | 99.5 | 14.7 | 23.6 | 15.6 | 15.3 | 13.6 | 13.9 | **16.4** |

**Flat traces (s0) generalize best in every architecture.** They hold 47–50% at k = 6 for D8, D4 and E. Under s0, the architecture ranking on the endpoint is:
- D8 68.2 ≈ D4 67.8 ≈ E 65.9;
- R-LN lowest at 59.0.

**Weight-tied recurrence does not help composition here,** even at matched FLOPs (R-LN against D8) or matched parameters (R-LN against D4).

**The test-time depth sweep** (R-LN and E; T = 1, 2, 4, 6; k4 and k6; s1) stays at 0–5.5%. Extra loops recover nothing.

## S2c: use of the stated-subgoal action and why s1 fails

- s1 models state a subgoal in **100%** of k ≥ 2 episodes, and s1sh models in 72–78% at k6.
- **The statements are usually wrong.** A post-hoc CPU diagnostic on one seed of D8×s1 and R-LN×s1 (150 items per category; first action only) checked whether the first stated word lies on a valid route, i.e. is reachable from u and reaches t within the reference length:

| category | true macro boundary | another valid intermediate | off any valid route | primitive first |
|---|---:|---:|---:|---:|
| k2seen (D8 / R-LN) | 84 / 78 | 9 / 9 | **51 / 57** | 6 / 6 |
| k2unseen | 32 / 19 | 13 / 7 | **95 / 109** | 10 / 15 |
| k3 | 3 / 2 | 17 / 17 | **127 / 127** | 3 / 4 |

  - Even on seen pairs, about a third of first statements are off-route. At k = 3 it is 85%.
  - A wrong statement makes the pushed subgoal unreachable, so the greedy proof fails.
  - Predicting the exact intermediate word requires solving the decomposition in one shot. That is harder than taking the next primitive step, which s0 learns to do robustly.
- **This mirrors stage 1 on Lean.** There, 5,976 proposed lemmas yielded 0 proved and 0 used.

**Shared failure mode:** in both settings the stated-subgoal action, as trained here, adds a high-variance commitment that the decoder cannot recover from.

## Scope and limitations

1. **Synthetic** (B+_5 braid rewriting with 6 macros). The Lean claim would need stage 3, which is not proposed (§ below).
2. Evaluation is **greedy with no backtracking.** Under search that can reject an unreachable subgoal and try another, stated subgoals might fare differently. That is a different test, AND/OR search with learned statements, and the frozen design did not include it.
3. **Single learning-rate setting** for all arms, disclosed in advance. R-LN's lower s0 score could partly reflect that.
4. **No macro action type** (addendum deviation 1).
5. The subgoal diagnostic is **post hoc** and descriptive, on one seed. It does not enter any verdict.

## Consequence for Programme S

- **Prereg §4:** stage 3 is proposed only if S1 or S2a/S2b is supported. **None is**, with S1 not supported in stage 1, so **stage 3 is not proposed.**
- The joint reading of stages 1 and 2 is that **stating intermediate propositions is not the cheap win at this scale:**
  - existing 5M models do not prove their own lemmas;
  - even in a clean synthetic domain with exact boundary supervision, small models trained to state subgoals compose worse than models trained on flat traces, in every architecture tested.
- A future attempt would need a verifier-in-the-loop for statements, i.e. search over subgoal candidates, or training that rewards only statements that are later proved, rather than imitation of boundary words.

## Cost

- **GPU:** calibration 0.049 GPU-h plus main 0.407 GPU-h, so **0.456 of 6**.
- **CPU (systemd-accounted):** calibration 0.08 core-h, main 1.38 core-h, and the diagnostic under 0.01 core-h; preparation was 0.6.
- **Programme S total:** 168.5 of 175 core-h.
- Item D runs under its own caps.
