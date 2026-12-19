# D1-E6 · Longer goal context on Ribeiro

The 11,240,320 parameter reference (82,880 tied embedding parameters) learned to predict human actions under both windows. Neither checkpoint closed any of the 453 roots missed by aesop and grind. Use the short byte reference for followups. The added context had little effect on the names that could be copied from the goal.

## Comparison

BF16, 4,000 updates of 16 draws on each arm, training seed 17, exact matched draws and 1,711,308 target tokens including EOS. Same 70,464 eligible pairs as E5. Four independent initializations from the same seed, two rates each. Measured 0.1079 exclusive GPU hours for all four, including interruption at update 250 and successful restart in the first run. Loop time excludes some setup and checkpoint work. Training precision, microbatching and padding differ from E5. Use within-series comparisons.

| Goal bytes | Nonpad | Padded positions | Approx. padded 6ND PFLOP | Peak GB | Loop seconds at 3e-4 / 1e-3 | Calibration NLL/byte |
|---|---:|---:|---:|---:|---:|---:|
| 192 | 12,497,309 | 15,859,136 | 1.07 | 0.86 | 79.3 / 81.0 | 1.05335 / 1.03065 |
| 704 | 22,202,477 | 45,984,016 | 3.10 | 2.19 | 116.0 / 91.0 | 1.07888 / 1.03723 |

These estimates exclude attention score work. Padded attention cells rose from 3.93 to 33.26 billion per run. At the selected rate, nonpadding throughput rose from 154k to 244k positions/s, while **target throughput fell from 21.1k to 18.8k/s**. Full goal visibility increased from about 33% to 90%. The fraction of action identifier occurrences after the first identifier already spelled in the visible goal increased only from 32.9% to 36.9%. This is a spelling diagnostic, not a premise resolution test.

## Same panel as E5

Both chose 0.001 on 362 short targets (11,115 bytes including end markers). Prefix of two tactics solves 59/512. Compare selection within the exact same eight retrieved actions per residual problem. Random order gives expected totals of 60.13, 61.11, 62.64 and 64.

| Ordering | +1 call | +2 | +4 | +8 | Rerank CPU seconds |
|---|---:|---:|---:|---:|---:|
| Lexical | 63 | 63 | 63 | 64 | <1 after retrieval |
| 192 | 61 | 62 | 64 | 64 | 393 |
| 704 | 61 | 62 | 64 | 64 | 526 |

At one call each model gains one and loses three against lexical order (paired exact p=0.625 each). At four calls the single extra solve over lexical is too little evidence to warrant the extra computation. Eight-call coverage is fixed by design.

| Greedy | Output tokens | Decode CPU s | Unsupported | Lean errors | Verified residual | Check CPU s |
|---|---:|---:|---:|---:|---:|---:|
| 192 | 11,830 | 1,523 | 93 | 360 | 0 | 853 |
| 704 | 11,518 | 1,881 | 67 | 386 | 0 | 952 |

Verification is single-action with a restricted grammar in original source prefixes. A correct intermediate step can fail this whole-proof criterion. Timing totals include 6,470 CPU seconds for the full E6 evaluation, excluding shared support collected in E5. The limited support (only five additional reachable proofs) and single seed preclude broad claims. See [runbook](../../../track_d/README.md).
