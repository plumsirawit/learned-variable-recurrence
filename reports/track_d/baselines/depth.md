# D0-E6 · Deeper local inference on Valid

## Freeze before new draws

E5 acquired four slots per model at the local 4,096-token cap. Extend to **eight** on all 244 Valid problems, then conditionally to 32 on a predeclared 64-site cost sample. The goal is to measure marginal benefit and resource use at the existing local settings. It does not resolve release prompt and checker uncertainty. No locked test. No selection by solve, numeric content, prompt length or truncation. The 64 sites are the first 64 of the existing E3 order by SHA-256 of D0-E3/filename. This order has already been used for development. Report denominators and intervals separately at 1, 4, 8, 16 and 32, and provide the wholly prospective curve omitting draw one. Do not present subset rates as full validation estimates without sampling uncertainty.

Preserve the checkpoint, original statement, tokenizer, chat, temperature, top-p, top-k, EOS, output length, reviewed grammar, named axiom check and two cold acceptances from E5. Keep all unsupported and truncated attempts. Continue the per-model RNG sequence with base 20261219 + 1000 × draw and add batch offset. Increase inference batch to 32, still with a final partial batch, and retain exact output IDs. This changes RNG consumption. Both checkpoints receive the same treatment. Run both fifth draws first. Continue only after verifying every stored row, no contention or resume timing anomaly, no memory failure and a credible cost projection. The pilot is one observation on each checkpoint, not a controlled throughput benchmark with equal completions.

Report per-model coverage and count beyond automation, balanced mixtures, paired discordant counts, cost of incremental solves, and failure classes. Estimate the cost of stopping after success separately from the measured cost to generate all draws. The first slot uses the earlier post hoc verifier recheck. Include independently verified prospective slots in isolation. E6 is existing-checkpoint inference under D0, with a separate planning ceiling of nine exclusive GPU-hours total. Do not preempt E23 main or any critical medium work. A 32-slot extension requires positive marginal yield at eight, enough time and a satisfactory cost projection. Stop earlier for diminishing returns. No deadline extension.

For the fifth draw, use the existing Transformers generation and enable expandable CUDA allocator segments for this process alone. Keep the 75% per-process memory fraction. CPU replay of all E5 data through draw three with the generalized version of the code reproduced the prior report byte for byte. Use the nine-hour limit including failed or interrupted GPU tickets, with a teardown reserve. Stage at 5, 8, 16 and 32 with a manual decision from observed rates and additional verified sites between stages. The 64-site prefixes include the same eight draws as in the larger panel. Prospective means removing the one post hoc draw. It gives seven draws by slot eight and 31 by slot 32.

## Draw five decision · 07:05 UTC

Both tickets finished with zero failures of the coordination process, no resume and all 244 rows reconciled. Total charge .8918 hours. Lean child CPU seconds were 657.28 / 708.71. GPU monitoring showed no competing process. The standalone fifth draw produced 83 / 93 verified attempts and 106 / 88 attempts without extracted code. Peak allocation was 18.20 / 18.22 GB. Rates were 431 / 403 generated tokens per second, versus 315 / 301 in draw four. Different completions and batch sizes affect both numbers.

At five draws Distill stayed at 117, including 42 outside automation. RL rose to 133, including 50 outside automation. RL alone solved 20, Distill alone four and both 113. Their separate automation unions reached 136 and 144. Distill added zero at a cost of 690,686 generated tokens. RL added four overall and three beyond automation at 632,852 tokens, or 210,951 generated tokens per additional proof beyond automation. Simulated symbolic-first early stopping reduces RL's marginal bill to 359,989 tokens (119,996 per additional proof). This is a local Valid readout. It does not reproduce the published test setting.

Proceed with the prespecified full eight draws. The next six tickets project to 2.68 GPU hours. The additional 24 draws on 64 sites would require 96 batches, roughly 5.5 hours at observed long-batch speeds. That is close to the nine-hour limit even without teardown. Reassess after eight, with 16 as a possible stopping point. Use `bash track_d/depth_after_search.sh` to run after the E30 sampling series.

## Eight draws · 12:26 UTC

The local checker verified the following sites on the full 244-problem validation panel. The fixed symbolic union covers 94. Each Distill or RL row includes the rechecked first draw unless explicitly excluded.

| Allocation | Solved | Beyond symbolic | Combined | Generated tokens | Simulated residual tokens with early exit |
|---|---:|---:|---:|---:|---:|
| Distill ×8 | 123 | 47 | 141 | 5,500,890 | 3,302,095 |
| RL ×8 | 138 | 54 | 148 | 5,056,204 | 3,021,168 |
| Four each, Distill first | 136 | 52 | 146 | 5,242,903 | 3,126,594 |
| Distill draws 2–8 | 122 | 47 | 141 | 4,817,817 | 2,952,680 |
| RL draws 2–8 | 134 | 51 | 145 | 4,424,176 | 2,726,410 |

At eight, Distill reached 50.4% (Wilson 44.2–56.6%) and RL 56.6% (50.3–62.6%). RL gained 17 and lost two paired sites, nominal exact p = .00073. The balanced mix gained two and lost four against RL, p = .69. These multiple comparisons are exploratory. Draws five through eight added 6 / 9 verified sites and 5 / 7 beyond automation at 1.8244 / 1.8256 exclusive GPU hours. That is approximately 558k / 361k actual tokens or 21.9 / 15.6 exclusive GPU minutes per incremental proof beyond automation. Lean children consumed 2,873 / 3,279 CPU seconds. Compared with the earlier four, the simulated symbolic-first early-exit token cost for each marginal extra falls to 312k / 201k.

Across 976 attempts per model in these four new draws the outcomes were 335 / 399 verified, 426 / 351 without code, 32 / 46 unsupported, 57 / 60 forbidden, 4 / 4 changed statements, 121 / 116 Lean errors and 1 / 0 timeouts. Peak allocation stayed below 18.22 GB. Every ticket completed without a resume. See [matched budgets](budgets.md) for the wholly prospective comparison.

**Decision.** At four and eight, the fixed 64-case subset rose from 28 to 30 and 31 to 34, respectively. All five gains were beyond automation. Extend to 16 only, after E37 GPU scoring. Sixteen more two-batch tickets at about 435 seconds each project to 1.93 hours, well inside the remaining 5.35 E6 hours. The full 32 extension at 64 cases is currently projected to exceed the nine-hour ceiling. Reassess incremental yield and cost after 16. Never select the next cases by outcomes. Reproduce via `bash track_d/depth_after_policy.sh`.

## 16 draws on the frozen 64-site Valid subset · 20 December

Draws 9–16 used 0.9731 / 0.9828 exclusive GPU hours, 1,274 / 1,450 Lean CPU seconds and 1,465,057 / 1,343,343 generated tokens in Distill / RL order. Peak allocation was under 17.39 GB. All 16 new two-batch tickets completed without resume.

| 64 fixed sites | Verified | Beyond automation | Union with automation | Tokens | Simulated early-exit tokens |
|---|---:|---:|---:|---:|---:|
| Distill ×8 | 30 | 16 | 36 | 1,450,761 | 914,273 |
| Distill ×16 | 36 | 18 | 38 | 2,915,818 | 1,702,579 |
| RL ×8 | 34 | 17 | 37 | 1,331,703 | 863,286 |
| RL ×16 | 35 | 18 | 38 | 2,675,046 | 1,620,034 |
| Eight each | 34 | 17 | 37 | 2,782,464 | 1,687,466 |

At 16 draws the RL set is contained in the Distill set, with one discordant case (paired exact p = 1). Removing the first post hoc draw from both yields the same 36 / 35 totals at 15 prospective draws. Distill added six and RL one verified case from eight to sixteen. Only two / one of these were beyond automation, giving 29.2 / 59.0 exclusive GPU minutes per incremental proof beyond that control. Of 512 new attempts each, 166 / 196 verified, 230 / 200 yielded no code, 54 / 54 had Lean errors, 36 / 33 were forbidden and 26 / 29 unsupported including one structural rejection.

Stop depth expansion here. At the observed rate 32 more tickets at 64 sites would cost about 3.91 hours, above the remaining 3.3941-hour E6 allowance. A smaller denominator would have little resolution given the marginal returns. Neither this slice nor the 244-case Valid result at eight estimates the official test result. Keep the test set closed.
