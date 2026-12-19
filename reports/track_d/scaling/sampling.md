# E14d · Does the capacity comparison change with eight attempts?

A supplementary comparison on the E9 panel, after its original four-arm results. E9 showed that the larger v2 pool supplies more wins when taking multiple draws, while greedy E14 results were noisy. The science handoff at main 559650b also suggests independent sampling as a strong control. Use a fixed draw budget at the root. This is a development diagnostic with shared prior exposure to this panel.

1. Use E9's 453 residual sites and identical generation method. In each batch, make one greedy proposal and seven draws at temperature 0.8 with seed 20261220 plus batch offset. No replenishment. Match 11.33M, 38.24M with the same data and 38.24M with shorter compute-matched training at both training seeds. Use the primary E14 rates. At seed 17 the reference is the archived wide-T slate. Keep the same truncated action grammar and deterministic all-goals finisher. No human action access.
2. Independently resample all six policies with seed 20261231 plus batch offset. Repeat the greedy slot as part of the eight, counting it against the budget. Compare the first eight against a 4 + 4 independent-restart policy and an interleaved 4 + 4 same-seed reference / large mixture. These share the same eight-slot cap. Separately report the 16-slot same-policy union. The second sample batch measures generation variance within a checkpoint. Two optimization seeds characterize different trained policies.
3. Recompute E10's eight simplification slots, now with the E9 finisher. Compare against E9's original fixed and lexical methods. Report gains over the control union, total paired differences and file intervals. Evaluate individual slots, including empty actions and failures. Check every credited proof twice in the original prefix and charge full standalone checking time even if a duplicate is cached.
4. No new training. Count the entire original E9 generation ticket of 0.0421 hours once in the four-hour scaling allowance and charge all new generation under E14. Require 1,000 guarded seconds before queueing the new generation and interrupt within 900 seconds. Keep CPU checks separate. Use an independent resumable host process to check the cached proposals in order. Do not take additional samples based on verification results.

The eight-slot identifier control reaches 21, 21, 26, 26 successes at 1, 2, 4, 8 slots on the 453 residuals. On the same panel E9 v1 T/J and v2 T/J reach 8/10 and 16/21 at eight. Beyond the stronger symbolic union they contribute 3/6 and 5/8 respectively. Count shared successes once. E14d still needs its independent model draws.

## Completed readout · 22:42 UTC

453 residual development theorems in 183 files. Each slot includes the fixed finisher. The cheap union solved 32 and name8 alone solved 26. Neither union nor mixtures have the same costs as a single greedy call. A slash separates the two draw streams for a given training seed. Each stream shares its greedy proposal. Intervals resample files and do not account for optimizer variance.

| Seed | Fit | Verified @1 | @2 | @4 | @8 | New @8 | Same-model 4+4 | 16 slots |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 17 | 11M | 10/10 | 12/10 | 15/11 | 16/16 | 5/5 | 15 | 21 |
| 17 | 38M | 12/12 | 13/14 | 16/16 | 18/19 | 7/8 | 20 | 23 |
| 17 | 38M short | 0/0 | 0/2 | 2/4 | 3/6 | 1/1 | 5 | 8 |
| 29 | 11M | 9/9 | 10/13 | 13/15 | 20/19 | 10/9 | 18 | 26 |
| 29 | 38M | 10/10 | 11/16 | 17/19 | 20/21 | 12/12 | 25 | 27 |
| 29 | 38M short | 2/2 | 3/3 | 6/5 | 7/6 | 4/3 | 8 | 9 |

At matched data, larger minus smaller at eight slots was +2, +3, 0 and +2. All four paired 95% file intervals included zero. Training seed and draw stream affect these rankings. The corresponding short, approximately matched-6ND comparisons were −13, −10, −13 and −13. Their intervals all excluded zero, with the least negative upper bound −.59 percentage points. The short fit reduces action exposure and updates, which could explain this disadvantage. The 4+4 mixture of sizes solved 23/20 and 21/25 with 9/8 and 10/12 new. Same-size restarts reached 20 and 25 for 38M. Complementarity exists but the mixture did not systematically dominate a restart.

**Token-aware sensitivity.** Ignore every verified candidate containing the declaration's short name as an identifier. Other candidates can still solve that site. Each 38M second stream lost one site, the 11M first-stream total was unchanged, and all control totals were unchanged. The strict 38M new counts were 7/7 and 12/11, always two above 11M. Each comparison gained five and lost three beyond controls. File intervals on these gains were [−.72, 1.65], [−.84, 1.76], [−.78, 1.71] and [−.63, 1.52] percentage points. They reuse the same sites and policies. No reliable positive capacity effect follows. The strict cross-size mixture reached 22/20 and 21/25.

The eleven new slates generated 1,651,440 tokens in a 724-second exclusive ticket. Peak allocated memory was about 1.28 / 2.49 GiB for 11M / 38M. The verification pass used 42,609.57 CPU seconds in 10,736 wall seconds with caching. For standalone cost, count the same verification time on each policy, including duplicates. At the frozen readout, generated plus check seconds per additional solve were approximately 594–1,377 at 11M, 495–813 at 38M and 1,401–6,029 for short 38M. These sums mix GPU and CPU durations, exclude training, and differ from parallel wall time. Source receipts retain separate components. The identifier control used 3,058 summed checking seconds and no generation. Measure proof yield under several slots for the new pretrained recipes if budget permits.
