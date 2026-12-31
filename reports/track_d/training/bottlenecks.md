# Diagnosing capacity under scarce supervision

## Literature and decisions

* [Hoffmann et al., Compute-optimal language models](https://arxiv.org/pdf/2203.15556) found roughly equal scaling of parameters and training tokens along the compute-efficient frontier in their dense language modeling regime. Moving from 11.33M to 38.24M is a factor of 3.37. E14 held example exposure fixed or reduced it. Character-level conditional imitation with masked goals, repeated examples and a sparse proof metric differs substantially from their setting. Treat full-sequence, action-target and distinct-target exposure separately.
* [Muennighoff et al., Data-constrained scaling](https://arxiv.org/pdf/2305.16264) found limited degradation for up to about four passes in their language model comparisons, followed by diminishing value from repeated data. Our v1 and v2 exposures of 4.35 and 1.72 nominal epochs involve sampling with replacement and near-duplicate theorem families. Neither constitutes a test of their law. Unique goals, target sequences and matched data streams matter.
* [Yang et al., Tensor Programs V](https://arxiv.org/pdf/2203.03466), especially Table 3 and Appendix J, motivate transferring tuned hyperparameters across width with a consistent maximal-update parameterization. Hidden-matrix Adam rates, initialization, attention logits and embedding/readout parameterization must work together. The present decoder has tied input/output weights, fixed .02 weight standard deviation, output projections divided by the square root of twice the depth, ordinary scaled dot-product attention and RMSNorm. Both depth and head dimension change. A global learning-rate multiplier alone would be an inadequate μP test. Preserve the AdamW comparison. Audit activation and update scales at matched stages. Pilot a width-only coordinate check before using μTransfer for a larger training campaign. The sign flip between two E14 learning rates already shows why calibration-only selection can be unstable.
* [Han et al., PACT](https://arxiv.org/pdf/2102.06203), sections 3–5, explicitly identify rapid overfitting of human Lean tactic data. They use kernel proof terms for tasks such as masked terms, type prediction, premise classification and theorem naming. Their reported held-out success increased from 32% to 48% across configurations including mathematical pretraining. Their joint tasks permitted substantially longer training. The comparison includes different training exposure and their Lean, model, search and pretrained context differ from ours. Test actual kernel-derived dependencies alongside complete source proofs. Keep a separate pure formal next-token stage. Predicting a list of referenced theorem names is a narrower experiment than PACT.
* [DeepSeek-Prover-V1.5](https://arxiv.org/pdf/2408.08152), sections 2–3, continues from DeepSeekMath, adding formal material to mathematics and code, supervised proof completion, verified iteration, proof-assistant rewards and tree search. [Goedel-Prover](https://arxiv.org/pdf/2502.07640), section 3.2, starts the proposer from DeepSeek-Prover-V1.5-RL and repeatedly fits the base on accumulated verified proofs. [Goedel-Prover-V2](https://arxiv.org/pdf/2508.03613) uses pretrained Qwen3 students, teacher data, staged synthesis, correction and further optimization. They demonstrate how useful data may be generated when a capable prior exists. They provide no estimate of a random-origin 38M student's ability to bootstrap. Use verified alternative demonstrations only after measuring novel yield. Include independent draws and simpler continuation controls in any search or correction comparison.

## What has been measured

E14 v2 seed 17 gave 14.38M action targets in 110.10M nonpadding positions per full fit, around 1.27 and 0.38 loss-bearing positions per parameter. With a 38M student the 6ND-matched treatment saw only 4.26M targets. Doubling draws added 32,701 unique pairs. Those figures cannot be directly compared to BPE token recommendations. E14b increased distinct pairs from about 87k to 183k, reducing held-out action NLL at both sizes. E9 found more verified residual wins at eight attempts. At matched data, the relative advantage of 38M in proof totals is inconsistent across seeds and optimizer settings. Distinguish overfitting from undertraining by measuring *curves* and a same-distribution training panel against validation. Final train loss alone is insufficient.

## E16 kernel and source acquisition

Use the pinned 3,760 v2 source files, retaining their original hashes, splits and C21 frontier. Query the prepared Lean environment only for declared modules in that manifest. For each theorem constant with a source range, collect direct theorem constants from the stored value, ignoring internal names and terms with direct admissions. The importer reads dependencies needed for ordinary elaboration. Only explicitly approved module records enter extraction. Neither locked declaration lists nor new train files enter selection.

The extractor emitted 114,368 theorem records, with 773,943 direct theorem references and at least one in 93,989 records. This includes compiled auxiliaries and aliases, so the raw count overstates usable supervision. Re-read exact source blobs, match named declaration ranges, reject ambiguous assignments, forbidden forms and comments, screen against the development and miniF2F Valid overlap index and deduplicate normalized statements. Match first-tactic traces by source line and declaration, requiring v2 pair membership when present. 46,769 records failed the structural subset, 627 were duplicate statements. The remaining 66,972 declarations across 3,171 files supplied 16,324,862 character tokens including separators. Of these 38,051 aligned with human first states. This is artifact extraction from a prepared build, with no claim of independent whole-script replay or a full transitive axiom audit.

| Supervision | Usable rows | Loss-bearing tokens | Median / p95 positions |
|---|---:|---:|---:|
| Complete source proof body | 27,358 | 2,426,695 | 227 / 479 |
| Filtered theorem dependency list | 26,271 | 3,108,825 | 267 / 509 |

Proof targets include 14,966 multiline strings. 16,400 differ from the first action. Single-action proof strings can overlap the existing imitation pool. Premise targets retain sorted, distinct ordinary names, with no claim of visibility at the original proof position or relevance of every implicit constant. Only whole filtered lists and whole bodies up to 255 tokens enter. The pure-language pool packs declarations separated by EOS into 31,884 full 512-position blocks. No external competition data or teacher generations enter these pools.

### Context sensitivity on completed E14 fits

Keep weights, target and denominator fixed within each pair. Use the suffix of the encoded pretty-printed goal. The 484 eligible first actions supply 20,658 target tokens. For the 448-window comparison require at most 63 action tokens so the total stays within 512. This gives 389 actions, 12,273 targets. The 448 condition exceeds the training prompt cap.

| Size / seed | 128 → 384 on 484 | 384 → 448 on 389 | 384 → 448 on 20 truncated short examples |
|---|---:|---:|---:|
| 11M / 17 | .70364 → .68752 | .68097 → .68106 | .65787 → .65959 |
| 38M / 17 | .69640 → .68160 | .67171 → .67146 | .65961 → .65482 |
| 11M / 29 | .71441 → .69885 | .68795 → .68817 | .68817 → .69226 |
| 38M / 29 | .70586 → .69303 | .68700 → .68682 | .69967 → .69632 |

At 384 the suffix truncates 62,535 / 223,421 training goals, dropping 18.63M / 74.42M goal tokens, and only 24 / 484 development goals, dropping 4,778 / 90,565. On eligible development actions 555 / 1,542 argument occurrences are present by exact identifier in the full goal. All 555 remain represented at least once at 384. Context beyond 384 yields very small aggregate changes and a slight advantage for the larger model on the small clipped stratum. This makes direct inference-time truncation an unlikely primary explanation of observed differences. Long training states, output cutoffs, unseen libraries, and the shift from intermediate training states to root-only evaluation remain plausible limitations.

### Exposure audit plan

Compare E14 full and doubled fits to the short fit, including alternate rates. Hold out a diagnostic sample of v2 training rows that were never drawn even in 24k steps, separately for each seed. Contrast it with the same number of sampled examples present in the first 3,556 updates and the fixed development panel. Measure repetition by exact pair and target string. Same-file unexposed loss measures memorization within this pool, conditional on a shared distribution and possible near duplicates. Development first actions have different support. This is retrospective, without updating any checkpoint or selecting new hyperparameters.

### Frozen E14 exposure audit

Sample 512 distinct pairs from those drawn at least once by step 3,556, and 512 never drawn even at 24,000 updates per seed. The latter condition uses a hypothetical extension for seed 29. At step 12,000, 194 and 210 of these unexposed rows nevertheless share their action string with some observed training row. Within-seed support is identical across sizes, rates and lengths. NLL is summed over action tokens and divided by their count.

| Seed | Peak LR | Steps | 11M exposed / unexposed | 38M exposed / unexposed |
|---|---:|---:|---:|---:|
| 17 | .0003 | 3556 | — | .79277 / .79549 |
| 17 | .001 | 3556 | — | .85959 / .84654 |
| 29 | .0003 | 3556 | — | .77302 / .80563 |
| 29 | .001 | 3556 | — | .83516 / .85490 |
| 17 | .001 | 12000 | .65359 / .66923 | .62629 / .65402 |
| 29 | .001 | 12000 | .64530 / .67638 | .62657 / .66721 |
| 17 | .0003 | 12000 | .62581 / .65865 | .56753 / .62396 |
| 29 | .0003 | 12000 | .61414 / .67003 | .55590 / .63290 |
| 17 | .001 | 24000 | .53935 / .59605 | .49748 / .58706 |

All matched comparisons show a larger exposed-row advantage at 38M than on unexposed rows. Under doubled exposure, the 38M gap grows to .08958, yet its unexposed loss also falls by .06696. The held-out development panel favors 11M at that dose. Both within-pool generalization and memorization are increasing. This leaves distribution shift and supervision quality live explanations. The .0003 rate gives clearer gains on unexposed train rows at 38M. At 11M it improves the within-pool NLL while degrading root-only development NLL. Tuning on training progress alone would be misleading. The short matched-compute fits underperform even on exposed rows. We have evidence of a budget and optimization interaction, with no identified compute-optimal scaling law.
