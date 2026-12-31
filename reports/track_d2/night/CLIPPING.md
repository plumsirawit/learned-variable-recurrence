# Seed 29 · supervised clipping review

[Reproducible statistics](balance.json) · [Offline grouping code](../../../track_d2/response_balance.py) · [Training decision](../demo/RUN.md)

After the 24-step warmup, all 161 updates still exceeded norm 1. Median pre-clip norm was 2.56. The median gradient multiplier immediately before AdamW was 0.390. This does not directly measure the effective learning rate because AdamW also rescales by its running moments.

The original schedule grouped similarly sized examples in blocks of mostly 96. The loss denominator was the number of answer and EOS positions across all three devices. It varied by a factor of 72.74. This means each individual target contributed very different weight to the gradient mean across updates. The smallest post-warmup quartile by label count had median norm 4.38, the largest 1.83. Spearman correlation between label count and pre-clip norm was −0.864. Mean sequence length and fraction of segment labels were also strongly associated (−0.862 and −0.824 respectively). These covariates move together and training examples differ across steps. The logs cannot identify a causal effect. Even the largest batches clipped.

| Fixed 185 updates | Labels per update | Padded positions | Sum of local microbatches | Synchronous positions proxy |
|---|---:|---:|---:|---:|
| Executed | 421–30,623 | 2,211,840 | 588 | 2,213,376 |
| Split and rebalance small groups | 3,386–4,192 | 2,156,288 | 2,001 | 2,156,352 |
| One length-bucketed batch per rank | 2,907–4,636 | 2,155,840 | 555 | 2,223,168 |

The proxy sums three times the busiest rank's padded positions per update. It excludes attention complexity, fragmentation and launch costs. Neither counterfactual has run on GPU. Rechecked every row, every response mask length and the total 712,212 labels, with the same frozen vocabulary, partition and 8,192 local position cap. Reversing the source block order reproduces both counterfactuals. No new dataset or checkpoint.

**Recommendation.** Test the one-batch-per-rank schedule first if new training becomes warranted. It bounds the label ratio at 1.60 on this snapshot with fewer launches. Preserve the shared global label denominator and ordered reduction, allowing different local shapes. Compare gradient norms, clipping, actual throughput, relative parameter movement and matched Lean results before choosing. Keep optimizer hyperparameters fixed in the first comparison. Do not infer that balancing alone eliminates clipping or increase the cap on the basis of these logs. Recompute the schedule and recheck capacity on each new snapshot.
