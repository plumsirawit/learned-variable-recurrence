# E30 · Does the curriculum ranking survive eight attempts?

## Protocol frozen before E29b and the compute extension

E23 main found lower held-out loss but fewer greedy solves as mixed block diversity increased. A single action can miss useful low-probability solutions. Test whether the discrepancy persists in the [E24 protocol](restarts.md). Evaluate **every** E23 main, E23 long and E29b model at training seeds 29 and 41. Reuse the earlier C attempts with their original checkpoint and the same two sampling streams. Use the fixed development roots and conditional second states, one greedy plus seven sampled actions, and strict original-prefix replay with the fixed postlude. Keep the historical 77-site control union, including the conditional identifier proposals. Compare prefix coverage, additional sites and standalone checks. Limit the second comparison to equal numbers of distinct eligible calls per site. Cache identical scripts across arms. Report resources actually used separately from simulated standalone costs.

Primary contrasts within each width compare repeated C against short C, broad against narrow, fixed against broad, and expanded against fixed. Compare 38M against 11M within each curriculum and 11M long against 38M broad at approximately equal padded 6ND. Also report narrow against repeated C, expanded against broad and repeated C, and long against 11M broad. Preserve both seeds and streams. File bootstrap intervals reflect variation by file conditional on these policies. Streams share greedy actions, sites and checkpoints, so do not count them as independent model replicates. Treat the 188 supplied states separately. No selection using the 512 additional E27 sites.

Run `bash track_d/curriculum_series.sh sample` and `bash track_d/curriculum_series.sh verify` in distinct Track D sessions after scheduling E23 long. Each waits for the two reference readouts. Four guarded tickets of eleven slates each should cost about .84 exclusive hours total given E24. Use the existing common lock and 12-hour cumulative guard. Keep 54 shared Lean slots with the memory floor. Render with `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.curriculum_search table`. In the table generation seconds include both branches and repeat for each comparator. Steps seconds sum first and repeat invocation times for that branch, including hits in the shared cache.

## Four streams · 12:42 UTC

Read each row as seed 29 streams 0 and 1, then seed 41 streams 0 and 1. Counts are verified at eight slots out of 512 roots. Additional counts are beyond the original 77-site portfolio. All results and paired file intervals appear in the [table](curriculum_search.tsv). The separate second branch has just 188 supplied states.

| Curriculum | 11M solved | 38M solved | 11M additional | 38M additional |
|---|---|---|---|---|
| Short C | 57,59,49,51 | 57,57,50,50 | 6,9,5,4 | 7,6,7,6 |
| Repeated C | 57,60,53,54 | 57,64,58,54 | 8,9,6,6 | 8,12,9,7 |
| Narrow | 53,57,55,52 | 58,59,56,59 | 7,8,5,7 | 7,6,8,8 |
| Broad | 60,59,51,52 | 58,58,59,54 | 11,10,4,5 | 9,9,7,7 |
| Fixed | 56,62,51,55 | 59,60,49,53 | 4,7,6,6 | 8,8,4,9 |
| Expanded | 62,57,47,52 | 62,58,55,56 | 10,5,4,5 | 10,9,7,5 |
| Broad long | 59,63,47,59 | — | 10,11,2,7 | — |

**Repeated formal exposure merits replication.** At 38M, stretching the dense schedule fourfold on the same formal source yielded 0, 7, 8 and 4 more strict completions than short C at fixed slots. Limiting each site to the smaller count of distinct eligible calls gave +6, +8, +11 and +8 with 2,265–2,308 calls per comparison. Only the +11 interval excluded zero. At 11M the matched-call differences were +4, +4, +6 and +1. Relative to 11M repeated C, 38M repeated C gained 0, 4, 5 and 0 at fixed slots or 1, 8, 8 and 5 at matched calls, with 1, 3, 2 and 3 extra at matched calls. All four matched width intervals included zero. A post hoc per-site minimum call count requires knowing both slates. It changes the comparison when rejections and duplication differ between policies.

**Curriculum diversity and equal arithmetic.** At matched calls, 38M broad versus narrow gave +3, +1, 0, −4, and expanded versus broad gave +5, −3, −5, 0. No consistent proof gain from the larger pools. Long 11M relative to 38M broad gave +2, +6, −11, +3. The longer smaller model's slight greedy advantage did not survive all four comparisons. No recommendation to scale further follows. Supplied-state strict completions ranged from 0 to 4 across arms with at most two beyond the union. These small counts limit conclusions on multistep planning.

**Cost.** Four E30 generation tickets used .9008 exclusive hours. With exact reuse of prior scripts, the four verification and reconciliation batches consumed 258,001.20 CPU seconds (71.67 hours) and 12,906.65 elapsed seconds, sharing workers with training-data verification. Standalone 38M repeated C would require 2,481–2,567 root calls and 6,823–7,157 summed verifier seconds per run before early exit. Count all sampled slates and rejected outputs when budgeting.

### Complementarity after E33

The post hoc 114-site portfolio covers most E30 additions. With repeated C, the 11M four-run residual fell from 8, 9, 6, 6 to **2, 3, 3, 1** and 38M from 8, 12, 9, 7 to **2, 4, 4, 1**. The short C residuals were 1, 3, 2, 2 and 1, 0, 1, 2. Broad left 5, 4, 2, 1 and 3, 2, 2, 1. Expanded left 4, 2, 0, 1 and 4, 3, 3, 2. Each number is an occurrence count on one run. Additional neural coverage is small compared with the gains from supplying earlier declarations. This larger symbolic union also has a higher verification budget. Regenerate via `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.local_margins e30`.
