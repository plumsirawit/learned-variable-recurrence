# E49 · Does an earlier theorem statement help free generation?

Select the first name in the E45 interleaved list having a usable earlier E43 theorem header. Use only the text before its proof separator, flatten whitespace, show up to 128 encoded positions including name and delimiters, leave the original goal visible, and mark truncated headers with an ellipsis. The suffix prioritizes conclusions over initial binders. The control contains the identical name and a question mark for every encoded header position. This isolates additional mathematical content at identical input length and identical label offsets. It does not separate type structure from useful new identifiers in those types. The string extraction can miss an earlier theorem or retain only a fragment of a complex binder. Treat these as source snippets. Never load the target proof into context. Retain E45 names in both arms if no header fits.

| Frozen panel | Full header | Truncated | Unchanged | Prefix positions |
|---|---:|---:|---:|---:|
| Training | 9,336 | 3,357 | 1,746 | 1,140,509 |
| Main | 328 | 126 | 58 | 41,637 |
| Additional | 318 | 129 | 65 | 41,319 |

Use E46 parent weights, exact action targets, schedule, learning rates, two widths and two seeds. No specialized architecture. Treat E46 G and L as additional controls on mask distribution shift and on trading multiple names for one statement. Primary comparison is typed versus masked. Report held-out human action likelihood and at least one paired generation stream of Lean verification if the input intervention affects prediction. Use the same two panels, with no human-premise intervention. Preserve negative results. The two E49 arms share the same fallback even when the goal has no context space. No pilot above 50M.

Build the input inventory via `THREADS=1 CORES=12-13 bash track_d/cpu.sh track_d.type_context`. E49 uses exactly the existing training files and E45 site membership. Inputs are independent of the action labels and internal to the workspace.

## Preflight and training

Each of 15,513 rows reproduced the entire unaugmented E46 tensor, including padding and all target labels, before adding either snippet. At seeds 29 / 41 the new arms each use 13,997,619 / 13,997,355 nonpadding inputs, of which the mask changes 2,761,655 / 2,760,631. Exactly 1,992,981 / 1,994,566 labels are scored. Score both models on both interventions on sites where a snippet fits, using identical eligible human labels. Use two training seeds. This cross-check distinguishes supervised changes from an acute reaction to the context swap.

Use the same CPU wrapper with modules `track_d.type_supply` and `track_d.type_adapt preflight`. Then `bash track_d/type_series.sh fit` after the last E47 downstream ticket. Admission requires 2,200 guarded seconds per request, with each of the four isolated turns limited internally to 480 seconds. Estimate .2 hours from earlier adaptation costs. Two training traces per ticket, using paired seed-dependent order and the same optimizer as E46. Test rerun after sharing the training helper passed all 113 tests.

### Paired proof evaluation plan

If the likelihood check across the available headers warrants a transfer test, run `bash track_d/type_verify.sh sample` and `bash track_d/type_verify.sh verify` separately. Use only stream zero, identical to the E46 first sampling stream, across all 1,024 original roots. Four isolated tickets with the same internal 480-second bound. The common E46 evaluation now accepts explicit context adapters. The original arguments and paired contrasts are preserved by default. The new masks and snippets never enter the Lean environment. Compare first-action and eight-slot proof yield, equal eligible calls and incremental coverage beyond the symbolic union.

## Transfer decision · 18:33 UTC

Both models trained on snippets beat their own masked controls in main-panel human likelihood at both seeds. Differences in matched training and inference NLL are small, about .003–.006. At inference the models trained on masks also score better when supplied real headers in all four comparisons. Cross-interventions are distribution shifts. Run one paired generation stream on each panel. Freeze this decision before the remaining additional likelihood results. The serial E53 queue checks for the local type-release decision at the end of each complete pair and waits for all likelihood results before issuing E49 generation requests.

## Crossed likelihood

For rows where an earlier header fits and the human target is representable, score four policy and input combinations. Columns list training / inference contexts. M denotes an equal-length question-mark mask and T a source snippet. Lower is better. Main has 432 labels, 18,278 target tokens. Additional has 413 labels, 18,090 tokens.

| Panel, width, seed | M/M | M/T | T/M | T/T |
|---|---:|---:|---:|---:|
| Main 11M 29 | .65549 | .64921 | .68617 | .64957 |
| Main 11M 41 | .66116 | .65632 | .68006 | .65611 |
| Main 38M 29 | .64422 | .63592 | .73128 | .64163 |
| Main 38M 41 | .64858 | .63948 | .70711 | .64397 |
| Additional 11M 29 | .65806 | .65067 | .68716 | .65137 |
| Additional 11M 41 | .66472 | .65879 | .68811 | .65779 |
| Additional 38M 29 | .65266 | .64199 | .73154 | .64663 |
| Additional 38M 41 | .64679 | .63753 | .70563 | .64323 |

The matched T/T versus M/M comparison favors real headers in all eight cells. Supplying a header at inference to the mask-trained model also improves all eight, outperforming the typed model on real context in six, including all four 38M cells. The typed models lose much more under mask substitution, particularly at 38M. The interventions differ in distribution shift and lexical information. These data cannot distinguish copying missing identifiers from understanding a theorem type. They do not establish a proof improvement. The CPU likelihood pass used 6,857.63 CPU seconds and 3,499.29 elapsed. The four paired generation tickets used .2337 exclusive GPU-hours.

## Proof results · 20 December 20:28 UTC

The likelihood improvements do not consistently translate to verification. For 11M the header minus mask differences at eight proposals were −1, −3, −4, −1. For 38M the differences were −1, +4, +6, −5. Each file interval includes zero. Matching eligible calls per root gives −1, −3, −5, 0 at 11M and +1, +4, +4, −4 at 38M. All these paired intervals also include zero. The aggregate 38M and 11M typed counts tie despite the larger model's likelihood advantage.

| 2,048 site-seed outcomes per arm | First | Two | Four | Eight | Beyond original | Beyond broad | Eligible calls | Sampled tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 11M mask | 137 | 163 | 198 | 255 | 51 | 4 | 9,782 | 662,184 |
| 11M type | 136 | 156 | 196 | 246 | 50 | 4 | 9,724 | 659,264 |
| 38M mask | 136 | 165 | 192 | 242 | 46 | 11 | 9,322 | 657,176 |
| 38M type | 138 | 171 | 198 | 246 | 48 | 13 | 9,316 | 653,539 |

These are sums over two seeds on the same 1,024 roots. Both seeds see identical sites. The slightly higher marginal yield at 38M is also present in the mask control. Keep the E46 short name list as the simpler reference. The data leave open better ways of selecting or representing a type, especially when the statement prefix was truncated.

All 721 suffix checks across reports agreed. The four verification jobs consumed 72,283.03 CPU seconds and 1,766.69 summed wall seconds. New training and generation together consumed .4143 exclusive GPU-hours. See [arm results](type-arms.tsv) and [paired results](type-pairs.tsv), reproduced via the CPU wrapper with `track_d.free_table types arms` and `track_d.free_table types pairs`.
