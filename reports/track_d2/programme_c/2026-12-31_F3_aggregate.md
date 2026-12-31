# F3 · Optimizer and schedule at 5M

31 December 2026 · Zahedi · [Machine-readable aggregates](2026-12-31_F3_aggregate.csv)

**15 of 16 endpoints are available.** The occupancy guard stopped D4 Muon warmdown seed 1 at 20:36 CET. Its last logged development NLL was 0.6147 at 25,000 steps. It has no final result or checkpoint. The endpoint and any contrast requiring it are missing. No imputation or retry.

The 12 learning-rate trials and 11 of 12 dedicated main runs finished. Four AdamW cosine runs and two associated sweeps came from [F1 B](2026-12-31_F1_aggregate.md). All runs used L40S, bf16 and batch size 64. All logged losses were finite with zero skipped steps. R-LN-inj uses the separate depth-3 sweep for its primary tactic-only development NLL per character. D4 uses the trainer endpoint at four-decimal precision. Lower is better.

## Main runs

Best intermediate is the minimum trainer NLL at steps 5k through 25k. Exact match uses the trainer's development sample. Timing divides reported training seconds by 30,000 and includes evaluation and concurrent workload effects. The trainer did not record shared-core gradient or update norms.

| Architecture | Optimizer | Schedule | Seed | Primary NLL | Best intermediate | At | Exact match | ms/step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R-LN-inj | AdamW | cosine | 1 | 0.588158 | 0.5923 | 25k | 5% | 276.93 |
| R-LN-inj | AdamW | cosine | 2 | 0.589243 | 0.5919 | 25k | 4% | 278.23 |
| R-LN-inj | AdamW | warmdown | 1 | 0.584392 | 0.5980 | 25k | 5% | 243.30 |
| R-LN-inj | AdamW | warmdown | 2 | 0.583605 | 0.5970 | 25k | 3% | 243.73 |
| R-LN-inj | Muon | cosine | 1 | 0.568775 | 0.5767 | 25k | 5% | 252.13 |
| R-LN-inj | Muon | cosine | 2 | 0.565412 | 0.5727 | 25k | 5% | 249.63 |
| R-LN-inj | Muon | warmdown | 1 | 0.562062 | 0.5904 | 25k | 5% | 234.07 |
| R-LN-inj | Muon | warmdown | 2 | 0.562084 | 0.5890 | 25k | 5% | 252.20 |
| D4 | AdamW | cosine | 1 | 0.620700 | 0.6242 | 25k | 5% | 128.17 |
| D4 | AdamW | cosine | 2 | 0.616200 | 0.6202 | 25k | 5% | 128.13 |
| D4 | AdamW | warmdown | 1 | 0.615300 | 0.6263 | 25k | 4% | 143.30 |
| D4 | AdamW | warmdown | 2 | 0.609700 | 0.6208 | 25k | 5% | 147.97 |
| D4 | Muon | cosine | 1 | 0.601200 | 0.6001 | 25k | 6% | 135.20 |
| D4 | Muon | cosine | 2 | 0.595800 | 0.6004 | 25k | 6% | 149.87 |
| D4 | Muon | warmdown | 1 | missing | 0.6147 | 25k | — | — |
| D4 | Muon | warmdown | 2 | 0.587400 | 0.6118 | 25k | 5% | 135.87 |

## Paired differences

Optimizer differences subtract AdamW from Muon. Schedule differences subtract cosine from warmdown. Negative values favor Muon or warmdown, respectively. The interaction is the warmdown optimizer difference minus the cosine optimizer difference. A main effect averages the two corresponding paired differences within the same seed.

| Architecture | Seed | Muon at cosine | Muon at warmdown | Warmdown at AdamW | Warmdown at Muon | Muon mean | Warmdown mean | Interaction |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R-LN-inj | 1 | -0.019383 | -0.022330 | -0.003765 | -0.006713 | -0.020857 | -0.005239 | -0.002947 |
| R-LN-inj | 2 | -0.023832 | -0.021521 | -0.005639 | -0.003328 | -0.022676 | -0.004484 | +0.002311 |
| D4 | 1 | -0.019500 | — | -0.005400 | — | — | — | — |
| D4 | 2 | -0.020400 | -0.022300 | -0.006500 | -0.008400 | -0.021350 | -0.007450 | -0.001900 |

Muon lowers R-LN-inj NLL by more than 0.005 in all four matched comparisons. Warmdown does not clear that margin in all four. All observed D4 contrasts favor the corresponding change, but the missing D4 endpoint prevents a complete two-seed decision for either factor. The joint adoption condition remains unestablished.

## Learning-rate selection

Seed 1, cosine schedule, 10,000 steps. Both architectures selected 0.001 for AdamW and 0.01 for Muon. The Muon grid varies the block matrix learning rate and keeps the remaining AdamW parameters at 0.001.

| Architecture | Optimizer | LR | 5k | 10k |
| --- | --- | --- | --- | --- |
| D4 | AdamW | 0.0005 | 0.7665 | 0.6837 |
| D4 | AdamW | 0.001 | 0.7579 | 0.6707 |
| D4 | AdamW | 0.002 | 0.7735 | 0.6774 |
| D4 | Muon | 0.01 | 0.7329 | 0.6361 |
| D4 | Muon | 0.02 | 0.8018 | 0.6706 |
| D4 | Muon | 0.04 | 1.1117 | 0.8662 |
| R-LN-inj | AdamW | 0.0005 | 0.7611 | 0.6721 |
| R-LN-inj | AdamW | 0.001 | 0.7547 | 0.6529 |
| R-LN-inj | AdamW | 0.002 | 0.7519 | 0.6564 |
| R-LN-inj | Muon | 0.01 | 0.7275 | 0.6179 |
| R-LN-inj | Muon | 0.02 | 0.7709 | 0.6387 |
| R-LN-inj | Muon | 0.04 | 1.018 | 0.7576 |

## All measured recurrent depths

The pinned sweep measured depths 1, 2, 3, 4, 6, 8, 12 and 16. There are no measurements at 5 or 7. The CSV includes the full trainer curves, sweep values, elapsed seconds and final-batch position counts.

| Optimizer | Schedule | Seed | 1 | 2 | 3 | 4 | 6 | 8 | 12 | 16 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AdamW | cosine | 1 | 0.628049 | 0.591851 | 0.588158 | 0.589359 | 0.591745 | 0.592829 | 0.593316 | 0.593393 |
| AdamW | cosine | 2 | 0.624677 | 0.592536 | 0.589243 | 0.590725 | 0.593443 | 0.594407 | 0.594742 | 0.594826 |
| AdamW | warmdown | 1 | 0.621132 | 0.587937 | 0.584392 | 0.585178 | 0.586563 | 0.587117 | 0.587294 | 0.587289 |
| AdamW | warmdown | 2 | 0.617833 | 0.586511 | 0.583605 | 0.584619 | 0.586357 | 0.586988 | 0.587137 | 0.587165 |
| Muon | cosine | 1 | 0.608198 | 0.572725 | 0.568775 | 0.569687 | 0.572170 | 0.573070 | 0.573412 | 0.573419 |
| Muon | cosine | 2 | 0.601634 | 0.568494 | 0.565412 | 0.566638 | 0.569190 | 0.570039 | 0.570389 | 0.570472 |
| Muon | warmdown | 1 | 0.600541 | 0.565813 | 0.562062 | 0.563023 | 0.564876 | 0.565368 | 0.565519 | 0.565486 |
| Muon | warmdown | 2 | 0.597489 | 0.565346 | 0.562084 | 0.563029 | 0.565165 | 0.565843 | 0.566125 | 0.566158 |

## Cost

F3 used 27.26 of 32 core-hours and 14.46 of 18 card-hours including interrupted work and conservative shutdown allowances. Shared F1 baselines are charged only to F1. The revision 4 occupancy stop left no queued retries.
