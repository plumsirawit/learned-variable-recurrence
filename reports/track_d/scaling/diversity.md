# E14b · Does extra capacity need more distinct examples?

Additional exploratory comparison within the **same four-hour E14 budget**. Frozen before reading either 38M calibration score or any neural E14 panel result. Both matched-data 38M fits are complete. The observed runtime of 0.4275 hours combined makes a second data condition feasible.

E7 T to E9 T changed the number of distinct examples seen from 87,161 to 183,432 at seed 17. Keep the v1 character alphabet, 384,000 draws, causal action objective and optimizer settings. Repeat the 38,236,160-parameter matched-data sweep at 0.0003 and 0.001 on v1. Select by the same 362-action NLL. Compare both models on the same E14 panel using exactly the E14 metrics. The contrast of interest is how much the effect of expanding the pool differs by size. The v2 pool extends v1 with more files, not merely another randomized partition. Do not infer a universal dependence on dataset size.

Charge the archived E7 T reference ticket (0.1894 h) too, without adding its time twice to the overall ledger. If E12 seed 29 completes, budget its full ticket conservatively, including J. If at least 0.35 h then remains, repeat the selected v1 38M run at that seed. Two paired seeds will give an indication of sensitivity. Use the existing 11M calibrations and checkpoints without retuning. If headroom is inadequate, preserve primary E14 work and report the missing arm. The larger v2 budget experiment, if triggered, takes precedence. No access to test.

### Smaller pool fit and selection

The v1 38M sweep returned calibration losses .83382 at .0003 and .75839 at .001. Select .001 for seed 29. The v1 11M result was .75192. On the expanded v2 pool 38M calibration was .64316 versus .64925 at 11M. This sign change motivates measuring the actual paired proof and generalization differences. Both v1 38M fits took 0.4297 exclusive GPU hours and calibration took 470 CPU seconds. E14 charge before the v1 replicate and alternate-rate extension is 2.5510 hours.

### Paired smaller-pool results

| Seed | Parameters | Held NLL | Exact / head | ID P/R % | Parse | Audited applicable / changed | Direct + post | Added over 74 |
|---:|---|---|---|---|---:|---|---|---:|
| 17 | 11M | .79440 | 7 / 127 | 8.4 / 4.9 | 484 | 42 / 33 | 7 + 8 | 2 |
| 17 | 38M | .80333 | 15 / 137 | 10.0 / 6.1 | 486 | 67 / 50 | 16 + 16 | 2 |
| 29 | 11M | .79570 | 12 / 141 | 7.7 / 4.2 | 478 | 64 / 51 | 9 + 9 | 2 |
| 29 | 38M | .81559 | 12 / 142 | 9.3 / 5.1 | 480 | 70 / 58 | 9 + 7 | 2 |

At 384k draws the smaller pool had 87,161 and 87,028 distinct examples. On that pool 38M minus 11M yields +17 [1.68,5.01] pp and −2 [−1.91,+1.19] pp, with deltas in roots and intervals in percentage points. The increase is unstable and the extra coverage beyond the control union is identical for all four. Expanding to v2 reduces held loss in all comparisons. It adds nine and seven proofs at 11M, loses ten and breaks even at 38M. The raw interaction is negative for these two seeds. The amount of extra utility over controls rises from two to 4/6 at 11M and 3/7 at 38M. This supports testing richer objectives while preserving standalone symbolic controls. It cannot tell us how either size would respond to a much larger pretraining corpus.

The last 38M fit cost 0.2145 exclusive hours. The partial metadata rejection consumed 435.97 CPU seconds and did not enter the score. Restored cached decoding was counted once. Both smaller-pool readouts and audits including the failed start cost 10,389.61 CPU seconds. Standalone decode plus compiler seconds per additional proof were 621 / 699 and 559 / 630 in table order.
