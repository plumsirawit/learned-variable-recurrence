# D2 formal exposure · 21 December 2026

**Historical census.** This analysis predates the release amendment. The [current GREEN pack](f2/green_verify.json) is much smaller. See [updated decision](PROPOSAL.md).

[Recompute](../../track_d2/f2_exposure.py) with the pinned environment and private pack using `python -m track_d2.f2_exposure`. [Receipt](f2/exposure.json). No training, model allocation or protected split access. Run once on CPU and compare the pack digest before counting. Restrict to predicted positions 1 through 38,633,472, omitting the initial context token and final tail. Count exact 32-token windows independently in each prefix. Never span fields, controls or document boundaries. “Recurring” counts the union of target positions in overlapping windows encountered before, including within a single field. Count theorem parents touched by any view separately from complete source declarations. This differs from the [inventory](DATA.md) view order.

| Dense updates | Predictions | Theorem parents touched | Complete source theorems | Direct positions | Recurring / content |
|---:|---:|---:|---:|---:|---:|
| 98 | 9,633,792 | 23,573 | 8,194 | 800,987 | 34.9% |
| 196 | 19,267,584 | 29,227 | 16,317 | 1,588,271 | 42.0% |
| 294 | 28,901,376 | 31,784 | 24,417 | 2,365,048 | 46.2% |
| 393 | 38,633,472 | 32,688 | 32,671 | 3,158,276 | 49.1% |

From the first to the last interval, additional theorem parents fall from 23,573 to 904. The final interval still supplies 8,254 additional complete source theorems and roughly 4.02M new distinct 32-token windows. The data support finishing a single pass. They do not establish marginal solve rates. A second identical pass adds no new windows or parents, although optimization may still benefit.

| Model size | Current predictions / parameter | Pass equivalents for one prediction / parameter | Extra predictions for that illustration |
|---|---:|---:|---:|
| 46M planning reference | 0.840 | 1.19 | 7,366,528 |
| 126,642,432 | 0.305 | 3.28 | 88,008,960 |
| 1B | 0.0386 | 25.88 | 961,366,528 |

One prediction per parameter is an arithmetic comparison, with no evidence for its optimality. The actual prior F2 engineering smoke used 42.15M parameters. The 46M planning row does not authorize training. The 126M request remains a single pass followed by one SFT pass. Keep the 1B row for supply planning only. At 98,304 predictions per update, another 100 update block consumes 9,830,400 positions. For each incremental E delivery, measure how many such blocks it can add after family exclusions and overlap accounting. Separately report budget in complete supervised proofs, transitions, alternative verified paths and masked labels.

### Decision procedure for future authorization

After independent exclusions and a usable new supply, compare one fixed budget of additional updates drawn from fresh approved families against an equal number of repeated updates from existing families. Preserve the initial formal checkpoint, fixed tokenizer, matched optimizer schedules, one unchanged subsequent SFT pass, seeds, same held-out development families and identical symbolic and model inference limits. Track exposure by parent, exact spans, complete proof count and concentration. Measure verified gains, regressions and costs against symbolic-only and the original checkpoint. No data source earns admission from loss alone. Stop expanding reuse when additional verified coverage fails to justify the cost, clipping persists or transfer to fresh families deteriorates. Capacity and task difficulty may change this decision at larger scale. No experiment on language transfer, no repeat arm or substantive fit under this planning calculation.
