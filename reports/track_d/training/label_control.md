# E58 · Does verified replacement help free generation?

[E46](context_generation.md) jointly samples 28 human actions and four verified alternatives at each update. Its L comparison to G isolates the presence of earlier names. The choice of the 925 roots with a local alternative, and the value of using their verified labels, are still confounded when comparing L with unadapted policies. [E37](local_policy.md) found little advantage in fixed-slate ranking. Free generation allows the action itself to change. Measure the contributions separately with all else held fixed.

Reuse the two E20 C parent seeds and widths from E46. Use the identical E46 L prompt for every training and development state, the same 1,536-step AdamW schedule and the exact E46 first 28 human rows per step. Freeze three conditions.

* Uniform fills four slots with an independent permutation stream of human targets from the E46 pool.
* Same fills those slots with the original human action for the precise prompt selected by E46 L, in the original order.
* Verified is the existing E46 L, including its selected alternatives. Reuse its immutable generation and Lean checks at stream zero.

Primary contrast is Verified minus Same. Same minus Uniform measures selection. Include Verified minus Uniform. Report token counts and differences in supervised density. Alternatives can be identical to human actions. Do not label an original action wrong because another verified action exists. All four variants per new condition start from the same four parents as their matched controls. These are previously verified retrieval demonstrations. No RL, teacher generation or on-policy update.

Run the E46 eight-draw protocol on both 512-site panels, comparing within each width and seed at fixed slots and equal eligible Lean calls. Check generation receipts, reconstruct the exact scripts, require independent clean and suffix checks, and count how many additional successes lie beyond the broad symbolic portfolio. Report file intervals. Evidence from these panels is exploratory. Use the usual complementary cost diagnostics and a one-hour sublimit for the two new adaptations and generation across all four parents. Stop and review on hardware interruption, drift or disagreement. Do not use more protected sites.

## Preflight

Rebuilt all 1,074 alternative action rows and all corresponding original human actions and checked their exact tensor equality with the E46 inventory. Of these 250 were identical. Of 6,144 selected slots at seeds 29 and 41, 1,501 and 1,526 were unchanged. Each arm has 25,165,824 padded positions. The uniform control draws 6,144 distinct prompts in the four slots. The two other controls use all 925 selected sites. Every development prompt reproduced the entire original E46 L input before sampling.

| Condition | Selected-slot labels 29 / 41 | Total labels 29 / 41 |
|---|---:|---:|
| Uniform | 266,327 / 262,849 | 2,117,338 / 2,115,210 |
| Same | 221,012 / 220,848 | 2,072,023 / 2,073,209 |
| Verified | 141,970 / 142,205 | 1,992,981 / 1,994,566 |

The verified label change reduces selected-slot labels by about 36% and total labels by about 4%. The optimizer averages over all action tokens in each step. Matching steps and prompts still changes gradient weighting.

Reproduce with CPU modules `track_d.label_control` then `track_d.label_fit preflight`. Use `bash track_d/label_series.sh fit` and `bash track_d/label_series.sh check` independently. Only fit submits GPU work after the last E57 inference receipt. Use explicit 550-second guard checks and 480-second internal limits, with one isolated ticket per fit pair and per generation pass. The original control's output files are read-only. Generate paired and per-arm TSV with `track_d.free_table labels pairs` and `track_d.free_table labels arms` under the same CPU wrapper.

## E58 results

| Width, seed | Uniform / Same / Verified, 8 slots | Verified − Same at matched calls | Outside 149-site controls, U / S / V | Outside 242-site portfolio, U / S / V |
|---|---:|---:|---:|---:|
| 11M, 29 | 108 / 111 / 120 | +13 | 16 / 20 / 24 | 3 / 2 / 2 |
| 11M, 41 | 110 / 117 / 129 | +14 | 17 / 20 / 28 | 2 / 1 / 2 |
| 38M, 29 | 106 / 108 / 130 | +29 | 16 / 16 / 28 | 4 / 3 / 4 |
| 38M, 41 | 113 / 114 / 128 | +15 | 18 / 19 / 26 | 2 / 3 / 2 |

Each row sums two 512-site panels. The same 1,024 sites recur across rows. [Counts and costs](../evidence/E58-arms.tsv) and [paired comparisons](../evidence/E58-pairs.tsv) retain panel resolution. Same minus Uniform was +3, +7, +2 and +1 at eight slots, versus +9, +12, +22 and +14 for Verified minus Same. At equal eligible checks per site Same minus Uniform was +1, +9, −2 and −2. No claim of matching generation tokens or wall time.

Verified minus Same was positive on all eight width, seed and panel comparisons at eight slots. File intervals excluded zero in three of eight (main 11M seed 41 and both additional 38M seeds). For example, at 38M seed 29 the panels differed by +6 and +16, with intervals [0.00, 2.57] and [1.60, 4.73] percentage points. At matched calls four of eight intervals exclude zero. These are correlated comparisons on reused development data with no multiplicity adjustment.

The retrieval-derived alternatives transfer to the fixed closure task. The count outside the broader automation union changes by 0, +1, +1 and −1. Many alternatives teach actions already available to that portfolio. The label change also shortens targets and changes weighting. These results support testing short verified procedures with controls in future work. They cannot establish an advantage for external teachers, reinforcement learning or a new problem distribution. Incremental charges were .4092 GPU hours and 21.30 CPU hours including the control adaptation, new generation and checks. Original Verified receipts remain charged to E46.
