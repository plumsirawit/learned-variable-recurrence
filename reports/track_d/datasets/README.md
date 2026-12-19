# Data register · v1

| Source | Evidence and decision |
|---|---|
| Mathlib | [Pinned source](https://github.com/leanprover-community/mathlib4/tree/0c200c9b54fe785fbaeea52be8f47c60245788bc), local Apache-2.0 LICENSE. Read existing Ribeiro human traces only. Use attribution and preserve notices if redistributing. The trace hashes establish local identity, not independent validation of every extraction. |
| miniF2F | [Local snapshot](https://github.com/yangky11/miniF2F-lean4/tree/5746b7d6c47855ce1294bed87329618ff7f1bc31), MIT license inspected. Valid for evaluation only. Original Lean 4.24 sources can drift on our Lean 4.37.0-rc2. |
| [LeanTree](https://huggingface.co/datasets/ufal/leantree) | CC-BY-4.0 card, factorized Mathlib proof trees for Lean 4.19. Require attribution, release alignment, file mapping and replay before use. High overlap risk. |
| [NuminaMath-LEAN](https://huggingface.co/datasets/project-numina/NuminaMath-LEAN) | Apache-2.0 card, roughly 100k competition formalizations. Audit underlying problem rights, statement validity and solution provenance. Screen translated and paraphrased competition overlap before any sampling. |
| [DeepSeek-Prover-V1](https://huggingface.co/datasets/deepseek-ai/DeepSeek-Prover-V1) | Synthetic formal source with a custom license. Treat as teacher-derived, review terms and replay before adoption. |
| [OpenWebMath](https://huggingface.co/datasets/open-web-math/open-web-math) | ODC-By 1.0 collection. Underlying page rights and Common Crawl terms remain. Exclude from initial pilot. |
| Implication chains | Locally generated from a seed. No external teacher. Shared graph template intentionally tests in-family composition. |

Only the first two and locally generated chains have been used. Other rows are source-card assessments. No redistribution decision has been made.

## Trace selection and leakage

Use the frozen project file split. Before opening a trace, rank all pinned train filenames by SHA256 of C21 concatenated with the path. Select only the first 1,540. The C21 inventory uses the same order on a subset, so any selected member has subset rank ≤1,540. All 501 reserves have higher subset rank. This permits screening without opening reserve contents. See [C21 design](../../track_c/hypotheses/C21.md) and [inventory](../../../track_c/inventory.py).

26 files with errors excluded. 1,514 retained files supplied 96,814 tactics. Removed 995 duplicate normalized goal/action pairs and one invalid example. Screened goal token-set Jaccard ≥0.9 against all 5,847 already leakage-filtered project dev roots. No additional matches, as expected after prior filtering. Locked statements and solution files remained closed. This cannot rule out semantic equivalents, shared proofs, trace errors, cross-benchmark contamination or public checkpoint leakage. No promotion to a release corpus on this basis.

95,818 pairs, 41,928,743 UTF-8 bytes including two delimiters per record, median 339, p95 1,091. Only 33,233 fit fully within 256. The first imitation screen keeps 70,464 complete targets of ≤63 bytes and truncates the left context. With replacement, 64,000 draws are 0.91 nominal epochs. The private manifest records each input hash. [Aggregate manifest](mathlib-v1.json). Exclude derivatives of held-out examples before distillation or expert iteration.
