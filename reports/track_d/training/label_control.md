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
