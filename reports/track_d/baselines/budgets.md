# D0-E7 · Matching inference budgets across the prospective local draws

Use the already sampled second through eighth draws on all 244 Valid sites. The first draw preceded the current checker freeze and lacks the per-attempt completion timestamps. This is a retrospective analysis of wholly prospective draws. Do not change the extraction rule, rerun inference, interpolate proofs, or inspect Test.

* Wall time per checkpoint is cumulative measured run time of whole tickets in ascending draw order, adding each proof's two-pass verification completion timestamp within its ticket. Count all sites even at a partial round, using 1, 2, 3 and 3.5 hour cutoffs. Include the in-run setup, pipeline overlap, generation and final verifier drain. Exclude queue gaps, lock bootstrap and teardown outside the run, and earlier symbolic costs. Reject resumed runs.
* Per-theorem generated token allowances are 4,096, 8,192, 12,288 and 16,384. Stop at the first successful complete attempt or when the next attempt exceeds the remaining allowance, counting that unused suffix of the allowance as spent. Give no proof credit to incomplete attempts. Report total spent with and without a prior symbolic gate. This simulates a serial early-exit policy under the retained samples. Batched RNG under a new schedule may differ.
* Match the batch work more directly by counting padded transformer input positions (prefill plus generated length excluding the final unconsumed token). Charge every row through the longest generation in its batch, including finished rows. Use 1M, 2M, 4M and 6M cumulative positions per model and keep only whole batches. Charge Lean verification for every retained output with an unlimited drain. Report sites and incremental coverage over the fixed symbolic set. Padded positions omit variable attention and sampling overhead. They supplement measured run time.

Use the same token, digest, termination, original statement and replay checks as E6. Reconcile the final coverage against E6's seven prospective slots before accepting a comparison.

## Reconciled results · 20 December

All counts are out of 244 Valid sites, Distill / RL. Parentheses give sites outside automation. Both seven-draw runs lasted 13,110 seconds to the nearest second. The seven complete draws matched the E6 coverage, residual and token totals. All timestamps passed integrity checks.

| Budget | Verified (extra) | Finished attempts or tokens spent |
|---|---|---|
| 1 hour | 98 / 108 (29 / 36) | 402 / 388 attempts |
| 2 hours | 111 / 125 (38 / 44) | 817 / 828 attempts |
| 3 hours | 119 / 131 (45 / 48) | 1,348 / 1,348 attempts |
| 3.5 hours | 122 / 134 (47 / 51) | 1,624 / 1,624 attempts |
| 1M padded positions | 82 / 94 (22 / 29) | 224 / 224 attempts |
| 2M padded positions | 101 / 112 (30 / 37) | 452 / 452 attempts |
| 4M padded positions | 113 / 127 (40 / 46) | 924 / 892 attempts |
| 6M padded positions | 119 / 131 (45 / 48) | 1,380 / 1,380 attempts |
| 4,096 per site | 95 / 104 (27 / 31) | 765,690 / 735,201 tokens |
| 8,192 per site | 109 / 120 (36 / 42) | 1,350,098 / 1,272,824 tokens |
| 12,288 per site | 112 / 126 (39 / 45) | 1,876,625 / 1,744,680 tokens |
| 16,384 per site | 115 / 131 (42 / 49) | 2,370,805 / 2,177,814 tokens |

RL led at all inspected budgets. At 3 hours and at 6M padded positions it gained 20 and lost eight paired sites in each comparison. The six-million comparison used 5,989,836 / 5,996,736 positions and 3,947 / 4,363 summed Lean seconds. Both checkpoints required similar batched time despite RL generating fewer tokens. At 16,384 per site the symbolic gate would reduce the total charge to 1,938,521 / 1,846,415 tokens and yield 136 / 143 combined proofs. The release evaluation protocol remains distinct.

Reproduce with `THREADS=1 CORES=11 bash track_d/cpu.sh track_d.local_budgets`. This offline analysis cost 9.92 CPU seconds. Only approved validation outputs were read.
