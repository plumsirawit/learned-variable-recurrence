# E51 · Are local proof obligations more useful than whole proof terms?

Use [E50](../datasets/subterms.md) only after its full screening and lexical reuse audit. Require at least 86,612 distinct eligible 512-position blocks and no exact selected block shared with the other dense inputs. Keep the original E29b expanded seeds 29 and 41, both model widths, alphabet, initialization, optimizer, learning rate, stage boundaries, block and row schedule, formal source, human states and every action label. Each 32-row dense batch contains 4 formal source, 12 packed human state and 16 kernel rows. Replace exactly the 86,612 kernel blocks with a uniformly permuted, fixed-size sample of distinct E50 blocks. The single sample is shared by both seeds. Preserve repetition count for each slot. Reuse the prior E29b expanded results as the matched whole-term control.

This is a substitution of training text at equal distinct block count and dense label count. It changes which theorems appear, oversamples parents with many subterms, and changes the ratio of context to proof tokens. A gain could come from more goal-like text, not necessarily better mathematical reasoning. Never execute the printed terms as proof scripts. No external sources. Every weight starts at random. Train 6,400 dense steps followed by the identical 3,200 action-only steps. No post hoc rate selection. Preserve checkpoints before and after supervision.

Use E29b's main 512-root protocol, human action NLL and argument accuracy, fresh Lean applicability, independently confirmed open transitions and strict completions including the incremental count over the original 74 controls. Compare with both E29b expanded and E23 broad. Require the same support, report file-clustered intervals and both seeds individually. If promising, reassess under additional-root and multistep budgets. A change in prediction alone does not establish a proof advantage. Use this small comparison to decide whether a longer paired exposure experiment should use the expanded source.

Expected cost from E29b is roughly 0.55–0.65 exclusive GPU-hours for the four new fits combined plus separate CPU generation and Lean. The comparators require no repeat training. Run only after E47 child generation and E49 fits. Keep prior results unchanged.

## Preflight

The E29b union across both seeds excludes two of 264,988 E50 blocks. Sample without replacement from all 264,986 remaining. Both input files passed comparison against every prior non-kernel row, the calibration panels, dense block indices, the identical human action schedule and the deterministic subterm sample. Per seed use 104,857,600 dense labels followed by 3,844,121 / 3,848,981 action labels. Both preflight bundles loaded successfully on CPU. Peak rates .001 and .0003 for the two widths.

Reproduce using `THREADS=2 CORES=39-40 bash track_d/cpu.sh track_d.obligation_plan build` and then `verify`. The hashes of both private bundles are pinned in the training guard. Run `bash track_d/obligation_series.sh fit` and `bash track_d/obligation_series.sh eval` separately. Only the first submits tickets, one per fit with 1,400 seconds required and an internal 1,250-second cutoff. Each CPU evaluation waits on the corresponding training receipt.

## Results · 20 December 18:39 UTC

In the same 512 main development cases, replacing whole proofs with subterms **increased strict completions by 2, 9, 4 and 2**. This is directional evidence for the mix. Only one interval excludes zero, before multiplicity correction. At 38M, neither seed adds more than the whole-term arm beyond the 74 controls. The alternative formal source and state baseline remains competitive. Holdout losses and identifier recovery do not consistently favor subterms. The gains could come from making common simplification strategies easier to imitate.

| Size, seed | Pool | Calibration / held-out NLL | Identifier hits / 2300 | Parsed | Applicable | Changed | Direct | Strict | Beyond 74 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 11M 29 | E23 | .6218 / .6572 | 122 | 468 | 97 | 81 | 13 | 30 | 6 |
| | Whole | .6292 / .6651 | 114 | 474 | 67 | 50 | 11 | 20 | 2 |
| | Subterms | .6362 / .6641 | 123 | 482 | 74 | 58 | 11 | 22 | 3 |
| 11M 41 | E23 | .6184 / .6606 | 129 | 465 | 67 | 56 | 9 | 16 | 3 |
| | Whole | .6215 / .6539 | 109 | 437 | 59 | 49 | 7 | 17 | 1 |
| | Subterms | .6156 / .6517 | 114 | 469 | 68 | 52 | 12 | 26 | 6 |
| 38M 29 | E23 | .6051 / .6311 | 135 | 479 | 91 | 67 | 19 | 31 | 6 |
| | Whole | .6008 / .6244 | 142 | 478 | 91 | 70 | 16 | 32 | 6 |
| | Subterms | .5996 / .6299 | 109 | 463 | 97 | 77 | 18 | 36 | 6 |
| 38M 41 | E23 | .5935 / .6277 | 130 | 457 | 81 | 67 | 9 | 25 | 4 |
| | Whole | .5949 / .6237 | 137 | 474 | 87 | 70 | 12 | 26 | 4 |
| | Subterms | .5936 / .6252 | 131 | 479 | 90 | 72 | 14 | 28 | 4 |

Direct counts use the initial cold check. Strict combines direct and postlude after excluding target mentions. Subterm minus whole paired 95% file intervals in percentage points, in table order, were [−1.35, 2.06], [0.38, 3.16], [−1.05, 2.72], [−1.41, 2.25]. For 38M minus 11M on subterms the differences were +14 [0.87, 4.88] and +2 [−1.43, 2.29]. Given this seed dependence, carry both widths into the longer mixture comparison in [E53](exposure.md). No larger pilot yet.

The four new training runs used .5471 exclusive GPU-hours. CPU decoding, Lean and paired analysis used 18,081.95 CPU seconds and 2,069.76 summed wall seconds, sharing infrastructure with other studies. Training process CPU was recorded separately. Use the private report and hashes for the remaining paired intervals.
