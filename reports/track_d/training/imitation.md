# D1-E1 · one-action Mathlib development screen

Both teacher-free students verified **0/96**. Independent symbolic controls verified 11/96 in union. All 11 were reached by grind or aesop. The one-sided exact 95% upper limit for zero successes in 96 independent draws would be 3.07%. The roots share files and were screened by syntax, so treat that only as a scale reference. This is an early feasibility screen.

## Matched examples

Seed 17, 2,263,680 trainable parameters, 4,000 AdamW updates, two length-sorted microbatches of eight, peak lr 0.001, 200 warmup updates, cosine to 10%. Identical 64,000 draws with replacement, including 1,711,308 predicted bytes and end symbols. Suffix truncation operates on bytes and can split Unicode codepoints. No retrieval or inherited weights. Greedy decoding to EOS or 64 steps. Per-window figures exclude model loading and checkpoint serialization from loop times.

| Measure | 192 bytes | 64 bytes |
|---|---:|---:|
| Nonpadding positions | 12,497,309 | 5,761,157 |
| Positions with padding | 14,458,288 | 6,658,536 |
| Approximate 6ND training TFLOPs, padded | 196.37 | 90.44 |
| Training loop seconds | 833.03 | 400.02 |
| Training nonpadding positions/s | 15,002 | 14,402 |
| Last 100 update NLL per target | 1.064 | 1.052 |
| Generation seconds | 22.52 | 12.96 |
| Generated tokens | 2,390 | 2,529 |
| Distinct action strings | 82 | 77 |
| Operator rejected before Lean | 7 | 10 |
| Lean rejected | 89 | 86 |
| Summed Lean seconds | 235.43 | 215.13 |
| Verified | 0 | 0 |

Matched-data comparison only. One greedy call is a stringent proxy for a student trained on intermediate as well as closing actions. Traces supply input goals. Compilation uses the original file prefix through the direct theorem statement and checks the declared name's axioms. This differs from multi-step M4 search and subsequent full-file replay. Conservative syntax rejection can create false negatives. Shortening context halved training time here. Neither model provided a usable reward stream on development.

A lower-bound diagnostic counts the substring “unknown” case-insensitively in the last 550 characters of each retained Lean message. This appeared 52 and 48 times respectively. The two dominant first words were simp (56 and 52) and rw (34 each). No inference about all Mathlib errors, novelty or the benefit of a pointer mechanism follows from this count.

## Fixed and constrained actions

Independent control runs kept all 384 slots. The first pass missed two valid axiom reports because the parser excluded apostrophes inside declaration names. We preserved that run, corrected the parser with regression tests, and repeated all 384 checks. The corrected count is rfl 3, simp 1, grind 4, aesop 8. All 16 closing occurrences certified across 11 roots.

After seeing aggregate control results, we ranked these four tactics by conditional log likelihood including EOS. Replay is offline. At one call, 192 and 64 select simp 89 and 87 times, respectively. Both solve only 1/96, versus 1.21 and 1.29 expected when cyclically permuting their choices. At two calls, they solve 4 and 5, versus 4.29 and 4.28 permuted. Best fixed subsets in hindsight solve 8 and 11 at those call budgets. No observed gain over simple policies. Calls are matched, wall time is not. Exploratory selection and differences in tactic expense preclude a confirmatory test.

Next measure the actual supply of training successes, test loss weighting, and isolate identifier failures. Avoid scaling or reinforcement learning on the strength of training NLL.

## D1-E1b · per-action loss

The intervention averaged the byte losses separately for each action and then averaged actions, retaining the same sampled examples, initial seed and training positions. It shortened outputs sharply. At 64 bytes the decoder used 834 tokens across 96 roots, down from 2,529. At 192 it used 814, down from 2,390. Distinct outputs fell to 30 and 24 respectively. Both verified **1/96**, the identical simp proof already in the fixed portfolio. Neither added coverage. The 64-byte screen had 10 unsupported and 85 Lean failures, the 192-byte screen 13 and 82. The constrained two-call score was 5/96 and 6/96 respectively, below the hindsight grind/aesop pair at 11. The loss function changes behavior materially without a demonstrated practical win.
