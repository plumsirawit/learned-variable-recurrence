# Curriculum, width and verifier measurements · 20 December

[E20](../../track_d/scaling/pretrain.md) used a three-rate seed-17 grid then two confirmation seeds at ordinary AdamW. C uses 26.21M formal predictions from 16.32M positions followed by 3,200 action updates. T has the same padded budget with action supervision throughout. At 38M, C minus T gained 46 / 24 applicable actions, 43 / 21 changed open states and ten / seven strict proofs with common follow-up. Differences in verified proofs are less certain than the applicability results.

Against 11M C, 38M C reduced action NLL but changed strict coverage by −2 / +6 on the same 512 sites. Each confirmation seed gained just one count beyond a 74-site automation union. Earlier matched-compute shortening harmed coverage substantially. In seed 29 at 38M C, .001 gave final residual RMS 13.36 compared with 1.36 at .0003, and fewer extra proofs despite more strict solves overall. Check gradient clipping jointly with residual and relative update scales. [Per-phase probes](../../track_d/scaling/pretrain.tsv) are available.

[E19](../../track_d/training/density.md) suggests comparing any mechanism at equal numbers of supervised tokens in addition to equal positions. Masking dense labels on identical source blocks cost 40 / 31 applicable actions. A repeated quarter source cost 15 / 20. Alternative mathematical text can repeat supervised goals. E23 removes exact visible SFT prompts from the packed goal stream.

[E25](../../track_d/scaling/lean_throughput.md) reproduced all 1,945 identifier-script decisions including one timeout at 54 concurrent workers here. Measure a local sweep before applying this to Swart. The scripts preserve one Lean thread, independent cold checks, and exactly the same model inference batches.
