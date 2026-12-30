# When should supervised training stop?

30 December 2026 · Interim recommendation for January

**Try fewer repetitions and more distinct training examples.** The evidence
for overfitting on tactic prediction is stronger than the evidence for an early
peak in proof search. Keep the current four-pass parents intact for EI.

## What we measured

In [R1](R1_SPEC.md) every fit reached its lowest measured development loss
at update 20,000. Development loss went up in every subsequent probe
in all four fits while training loss kept falling. Tying gave up some
training fit and reduced the late deterioration on held-out files. It
did little to change the best observed development loss.

| Updates | Draws / row | Tied train | Tied dev | Untied train | Untied dev |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 5,000 | 0.33 | 0.6891 | 0.7468 | 0.6763 | 0.7397 |
| 15,000 | 1.00 | 0.4988 | 0.6588 | 0.4738 | 0.6643 |
| 20,000 | 1.34 | 0.4428 | 0.6561 | 0.4147 | 0.6606 |
| 25,000 | 1.67 | 0.3904 | 0.6598 | 0.3589 | 0.6750 |
| 30,000 | 2.00 | 0.3422 | 0.6790 | 0.3029 | 0.6972 |
| 45,000 | 3.01 | 0.2231 | 0.7725 | 0.1792 | 0.8201 |
| 59,852 | 4.00 | 0.1630 | 0.8766 | 0.1211 | 0.9437 |

Values are means across two seeds in nats per supervised character including
EOS. The probes use 2,000 rows each from file-disjoint v0.4 ALL train and
dev views. Training sampled with replacement. The ratio counts draws per
training row, so at 1.34 many rows have yet to appear. Probe spacing is
5,000 updates. We cannot localize an optimum between adjacent probes.

R1 used fixed depth. The [panel cost stop](STATUS.md) precludes a solve
comparison. The [original Programme C fits](https://github.com/plumsirawit/learned-variable-recurrence/blob/c3d79e45/reports/science_v2/programme_c/v032_training_table.md)
had no held-out pretraining validation slice. Their final in-sample mean
losses were 0.0905 for D8-84M, 0.1247 for D8-42M and 0.2931 for R-LN-21M.
On [Valid seed 41](https://github.com/plumsirawit/learned-variable-recurrence/blob/c3d79e45/reports/science_v2/programme_c/followup_A_valid41_analysis.md),
at 32 expansions they verified 23.0%, 25.0% and 26.6% respectively.
This ordering could also reflect architecture, optimization or search.
It cannot identify a causal effect of training duration.

## Smallest useful January test

1. Freeze disjoint file groups for supervised training, checkpoint
   choice, and a final internal comparison before any fitting. Keep
   selection and evaluation files out of EI collection and replay too.
2. Use a shuffled stream without replacement for a first pass and
   record distinct goals and tactic positions seen. Save checkpoints
   at 0.5, 1, 1.5 and 2 passes, with a four-pass comparison on a smaller
   pilot. Keep a common learning-rate trajectory. If an early checkpoint
   looks good, test a short decay from it to separate timing from an
   unfinished learning-rate schedule.
3. Pair verified solves on the same problems and search seeds at 8 and
   32 expansions. Record calls, generated positions, time and NLL.
   Pick a checkpoint on the selection files, favoring the earlier one
   when gains are unresolved. Confirm once on the untouched file set.
   Use the same starting checkpoint for each EI treatment and control.

A larger approved release could shift the optimum substantially. A
four-pass result on a small repeated corpus cannot set a universal pass
count. No new supervised run follows from this note.
