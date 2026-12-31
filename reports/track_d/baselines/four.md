# D0-E5 · Uniform four-slot coverage on Valid

Freeze before new data. E3 supplied one 4,096-token draw per checkpoint per theorem. E4 showed that fresh draws can help after a cutoff, but acquired only a selected subset. Measure all 244 miniF2F Valid problems under the exact E3 local prompt, frozen E4 reviewed grammar and original-statement verification with two independent cold successes required. Use E3's secondary rechecked draw as slot one, disclosing post hoc grammar tuning. Also report prospective slots two through four separately. Never include E4 or the small pilot draws. No test readout, protocol reproduction claim or teacher training.

Run every new draw on every problem with no early success filtering. Use E3 case order and batches of 16. For slots 2/3/4 use independent RNG bases 20263219, 20264219, 20265219 plus batch offset, same across models. Retain BF16, chat template, left padding, temperature .6, top-p .95, top-k 20, existing stop IDs, statement hashes and exact sampled tokens. Each new draw is one bounded ticket. Alternate first checkpoint between rounds. Start only after both E17 training turns have returned. The CPU-only V2 evaluations continue independently. This is D0 inference using existing checkpoints, separate from the E14/E17 student scaling charge.

Primary results are cumulative verified coverage @1/2/4 and a fixed two-plus-two mixture (first two draws from each). Report gains beyond the eight symbolic tactics separately, paired overlap, actual tokens, peak memory, GPU cost and verifier expenditure. Give prospective-only summaries @1/2/3. Quantify the increment from more generation against a symbolic-first deployment. The fixed symbolic gate allows a retrospective token saving estimate on solved problems, with no claim that wall time scales linearly. Use the same two new slots per model for a second mixture diagnostic comparing one new draw from each against two new draws from one model. No additional drawing based on results. Estimate 3.7 exclusive GPU hours from E3. No further full-panel draws in this series.

## Two-slot checkpoint · 20 December

All 244 Valid sites. The second, wholly prospective draw alone gave 89 Distill and 99 RL. Cumulative two-slot coverage including the earlier rechecked first slot reached 107 / 119. RL added 19 unique sites compared with Distill while losing seven. The nominal paired test gives .029, exploratory given multiple readouts. Adding the 94-site symbolic baseline gave 129 / 135 total, or 35 / 41 new. A one-of-each two-slot mixture reached 118 with 43 new, 137 combined. This reproduces the E3 union by design.

The second draws required 666,998 / 627,782 generated tokens at 302 / 280 tokens per generation second. Peak allocated memory was 9.10 / 9.11 GiB. Exclusive time was .6170 / .6266 hours and Lean CPU 698.49 / 794.10 seconds. Relative to cumulative first-slot coverage, those tokens added 12 / 15 sites before automation and only 3 / 6 after it. The second draws would have spent 494,944 / 478,087 tokens on the symbolic residual, about 165k / 80k tokens per additional site over symbolic plus first draw. This is a retrospective token calculation. No time-matched or original paper claim.

## Third draw · 20 December

The third draws alone verified 86 Distill and 100 RL, at 690,271 and 638,206 generated tokens. Exclusive time was .6073 and .6029 hours, verifier CPU 684.36 and 702.45 seconds. Primary cumulative coverage was 117 and 127, rising to 136 and 140 with automation. RL gained 18 and lost eight relative to Distill with 109 shared. Paired exact p = .076, descriptive only. After the second draw the third added seven and five sites respectively over the automation union. The third draws returned no extracted code on 103 and 91 sites respectively, the largest failure class. Without the earlier rechecked slot, the two prospective draws reached 105 and 114, or 127 and 132 combined with automation. These local development results do not establish reproduction of published test scores.

## Four-slot result · 04:05 UTC

| Draws on all 244 Valid problems | Verified | Extra over automation | Union | Generated tokens |
|---|---:|---:|---:|---:|
| Distill 1–4 | 117 | 42 | 136 | 2,711,191 |
| RL 1–4 | 129 | 47 | 141 | 2,531,712 |
| Two each | 126 | 45 | 139 | 2,609,881 |
| Distill 2–4 prospective | 111 | 38 | 132 | 2,028,118 |
| RL 2–4 prospective | 123 | 43 | 137 | 1,899,684 |

RL won 19 sites and lost seven relative to Distill at four slots. Paired exact p = .029 before any multiple-comparison adjustment. Two each gained four and lost seven compared with RL alone. Distill's fourth draw verified 91 but contributed zero new theorems. RL's fourth verified 101, two new overall, only one new beyond automation. These draws cost .5951 / .5888 exclusive hours, 666.47 / 679.34 Lean CPU seconds and 670,849 / 633,696 tokens. Across the six new tickets E5 consumed 3.6377 exclusive hours. The fourth draw produced no code in 102 / 90 cases. Additional independent samples at the same length may have diminishing value.

The independently reconstructed [E6 depth curves](depth.md) agree on all full-panel totals at two and four. If an oracle skipped all automation hits and stopped after an earlier verified success, offered four-slot token counts would fall to 1,742,412 / 1,614,752. This retrospective calculation does not predict realized batched wall time. On the first 64 validation cases the two models solved 28 / 31 and both reached 34 with automation. This is the smaller denominator for the conditional extension.
