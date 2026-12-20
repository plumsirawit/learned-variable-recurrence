# E29b · Representation versus distinct pretraining text

Use the validated E23 broad comparison as the standard for each width and seed. Keep 6,400 dense updates of 32 × 512 followed by the exact E20 tail. Each first stage has 104,857,600 targets. Preserve seed 29 and 41, selected standard C rates at 11.33M and 38.24M, ordinary AdamW, data ordering within the common supervised tail and all E14 controls. No teacher or competition data. This is dense co-training with [rendered proof artifacts](../datasets/kernel_text.md), distinct from PACT's full multitask suite.

| Treatment | Formal blocks | Disjoint packed state blocks | Rendered kernel blocks | Unique input positions |
|---|---:|---:|---:|---:|
| E23 broad | 23,913 | 71,739 | 0 | 48,973,824 |
| Fixed | 11,956 | 35,870 | 47,826 | 48,973,824 |
| Expanded | 23,913 | 71,739 | 86,612 | 93,319,168 |

Draw four formal, 12 packed state and 16 kernel blocks per update in both new arms. Use nested pool subsets by seed. Expanded preserves the first half of the E23 broad draw order within each original component. Keep the first kernel pass in shuffled order. Prefix pools are independently permuted for subsequent passes. Verify disjointness from the supervised tail at the same visible state-prompt level as E23. Kernel and source streams can express the same statements as other training examples.

Primary effects are fixed minus broad at identical block counts, and expanded minus fixed with identical component ratios and optimizer steps. The first contrast trades original text for proof artifacts at fixed pool size. The second increases diversity across all components. Neither isolates a gain from adding genuinely new theorems. Compare 38M minus 11M within each arm and the change in the width gap. Record raw and strict verified support, new proofs over the fixed union, standalone closure, independently checked transitions, action NLL, identifier use, gradient and activation measurements, saturation, throughput and cost. Use paired file intervals within seed. The earlier 512 sites are a development diagnostic. Report the fresh-site replication separately if used.

Proceed after the E23 main tickets and E6 pilot, following CPU verification and budget review. Four additional training tickets projected at ~1.1 exclusive hours in total, capped by the cumulative size guard. No larger student.

## Run decision · 04:56 UTC

The two CPU builds and separate reassembly checks confirmed 95,652 / 182,264 unique inputs, the component counts and order, complete 104,857,600-target pretraining stages and equality of the 102,400-draw action tail. Both use the E23 broad pool's exact admissible state set or a subset. No exact cross-stream duplicate was present. The 93.32M supply is a count of positions in different blocks from the same corpus. Across the two seeds the examples are reused.

The guard reports 19,736 seconds before charging the live E23 turn. Remaining E23 main fits are projected to use about 4,900 seconds and E29b about 4,050. Schedule E29b after the two E6 pilot tickets have completed. Keep this separate from any E23 long decision. Use five-thread CPU decode groups followed by the common Lean pool. Confirm both widths at both seeds and retain all outcomes.
