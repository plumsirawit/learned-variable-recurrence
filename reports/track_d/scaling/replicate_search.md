# E41 · Repeating the training exposure contrast on additional roots

## Freeze before any new generation

E30's matched-call improvement under repeated formal exposure at 38M was larger than the improvement at fixed slots. It could depend on the original sample or the call matching rule. Use a separate D1 experiment on the 512 additional E27 development sites with E33 site digest `3835dbd0be4aee02f01ee81210d3ea15bb4028435163692a988c8c8d0438b145`. Earlier greedy answers exist on these sites. The contrast and budget come from E30. No new selection from E27, E37 or E39 results. Leave the 516 withheld roots untouched. No checkpoint optimization.

* Run both C and repeated C for both 11M and 38M at paired seeds 29 and 41, with the two E24 sampling streams, no supplied second states. Keep all 512 sites, the same grammar, temperature, single greedy plus seven sampled actions, postlude and fresh Lean acceptance twice. Also require an independent suffix replay on every positive script. Fail closed on a disagreement.
* Report coverage at 1, 2, 4, 8, resource costs and paired file intervals. Primary comparisons are repeated versus short at fixed eight slots and equal unique calls within each width. Compare 38M versus 11M within each schedule. Report differences beyond the 75 controls and the 97-site union from E33 separately. No second-step proposal union in this panel. Do not treat four streams as four independent training seeds.
* Extra diagnostic for a deployable policy is a fixed cap on first two and first four distinct eligible calls from the same eight slots. No further generation or backfilling. This removes the need for a competing slate to set each site's stopping rule. Include early successes and exhausted slates.
* Charge all inference to the medium ceiling. Two 8-slate tickets are projected at about .24 exclusive GPU hours using the E30 rate on 512 instead of 700 sites. Expect 20–30 CPU hours with exact cache reuse. Run after E37 and D0's 16-slot check only if the remaining medium allowance including reserves is sufficient. Use E25 admission controls throughout. No full-cycle extension.

Reproduce with `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.repeat_check preflight` followed by `bash track_d/repeat_check.sh sample` and `bash track_d/repeat_check.sh verify` in separate sessions. Both eight-slate plans and the 512 ordered sites passed preflight. The launcher needs more than 2,000 guarded seconds before the first ticket. Costs below that threshold leave the comparison unstarted. Interrupted batches are reused only with matching input, order and checkpoint. The two-call and four-call policies ignore duplicates and invalid proposals, with no extra samples.

## Results · 20 December, 17:30 UTC

All 16 slates completed on the additional 512 roots. The fixed eight slots include a greedy first action. Every accepted script passed the original cold replays and 306 / 298 distinct suffix checks within the two seed bundles. The totals below sum the same roots over four runs (two training seeds × two sampling streams). They are descriptive repeated measurements. They cannot be interpreted as unique theorems or as 2,048 independent observations.

| Policy | k1 | k2 | k4 | k8 | Beyond 75 | Beyond 97 | Generated tokens | Eligible checks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 11M C | 62 | 92 | 132 | 180 | 22 | 8 | 696,995 | 10,559 |
| 11M repeated C | 86 | 114 | 149 | 197 | 22 | 10 | 700,428 | 10,293 |
| 38M C | 80 | 109 | 146 | 188 | 24 | 12 | 703,033 | 10,474 |
| 38M repeated C | 104 | 136 | 162 | 208 | 27 | 18 | 708,754 | 10,005 |

The repeated C fits use more pretraining on the same source. At 38M, repeated minus short C yielded +2 / +8 / +2 / +8 at eight slots and **+4 / +8 / +4 / +8** at equal eligible checks, ordered by 29 stream 0, 29 stream 1, 41 stream 0, 41 stream 1. The four matched-call 95% file intervals in percentage points were [−0.54, 2.14], [−0.20, 3.38], [−0.79, 2.34] and [−0.22, 3.48]. The two-call fixed cap yielded +5 / +7 / +7 / +5. The matched-call change beyond the 75 controls was −1 / −2 / +3 / +6. The exposure direction at 38M replicates E30, while incremental benefit beyond automation varies. At 11M the matched changes were +9 / +4 / +2 / 0.

At matched calls, 38M minus 11M with repeated C yielded −2 / +10 / +5 / +6. With short C the same contrast was +3 / +4 / +2 / −2. The largest single effect had paired exact p=.031 and a file interval touching zero. There are multiple correlated comparisons. The mean eight-slot difference of 2.75 roots per run with repeated C is too small to select capacity from this panel. Retain repeated C as a strong simple control against alternative curricula and measure multistep results at matched budgets.

Two tickets consumed **.2487 exclusive GPU hours** and 822.78 recorded generation CPU seconds. Lean verification, replay and readout together used 89,403.58 CPU seconds (24.83 core-hours). GPU startup and orchestration CPU are outside the generation counter. Reproduce [per-arm costs](replicate-arms.tsv) and [paired comparisons](replicate-pairs.tsv) via `THREADS=1 CORES=12 bash track_d/cpu.sh track_d.free_table repeat arms` or `pairs`.
