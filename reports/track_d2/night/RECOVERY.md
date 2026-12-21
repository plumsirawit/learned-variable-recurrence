# Data recovery at the phase boundary · 21 December 2026

[Rehearsal](../../../track_d2/data_recovery.py) · [Cross-check](../../../track_d2/recovery_check.py) · [Measurements](data_check.json) · [Separate model checkpoint evidence](../demo/RUN.md)

The three local CPU loaders consumed 1,400,051 dense predictions and 323,244 labels in 110 logical updates on the [untrained v4 candidate](V4.md). Every rank's input and target tensor digests matched between uninterrupted and restarted passes. The comparison covered 15 fresh worker processes. No weights, gradients, collective communication or optimizer steps. Earlier model recovery evidence stays quarantined with seed 29.

## What changed

* Use the first 14 complete updates in the historical order, 98,304 next-token pairs per update at context 2,048. Update 15 covers the remaining 23,795 predictions across ranks with 8,192, 8,192 and 7,411 predictions. The 781 missing final positions receive padding inputs and ignored labels. No wraparound. Restore the next unread prediction, including the one-token overlap needed for the next input.
* Use one local length-bucketed microbatch per rank for each of 95 supervised updates. The global denominator is the number of valid answers and EOS across ranks. A future mean-reduced optimizer must scale each rank's summed loss by three divided by that denominator. Do not average three local means. Revisit the smaller final dense update's learning rate before any future launch. The old warmup already exceeded this dense pass.
* Compare a continuous read with separate worker processes stopped after updates 14, 15, 62 and 110. These stops are at update boundaries. Restart three times. Store the pack, rights, tokenizer, loader versions, schedule order and loss counts in the plan. Check the trusted cursor digest, completed count, dense offset, supervised offset, label count and ordered per-rank history digests. Reconcile every digest against the continuous run and the independent coverage check.
* All 36 altered cursor, identity, order and simulated revocation checks failed closed. The driver retained the expected digest. A real restart requires a durable independently trusted digest plus the model's checkpoint ancestry. This exercise did not test a host crash, recovery from an untrusted disk or interruption inside a live optimizer step.

## Why two schedule measurements differ

The [separate proof view](view_check.json) and the full v4 package contain byte-identical supervision. All 9,087 row numbers differ because the main index also counts dense examples. Those integers break length ties, so the two schedules differ. They cannot exchange recovery cursors. The following figures use the **full** package.

| Metric | Original | Response balanced |
|---|---:|---:|
| Labels per update | 441–21,808 | 2,894–3,956 |
| Maximum divided by minimum | 49.45 | 1.37 |
| Padded positions | 1,094,400 | 1,044,288 |
| Sum of three times busiest rank | 1,094,400 | 1,120,896 |
| Rank microbatches | 300 | 285 |

This changes weighting and order, with fewer padded positions overall and slightly more on the busiest rank. It does not establish throughput or improvement in Lean solving. The [historical clipping correlation](CLIPPING.md) motivates a prospective test. Changing a schedule in a frozen experiment remains prohibited.
