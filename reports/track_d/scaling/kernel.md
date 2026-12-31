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

## Main results · 08:27 UTC

The [training and verification table](kernel.tsv) includes the E23 broad references. Each pair gives seed 29 / 41 on 512 original development roots. Extra counts are relative to the original 74 controls. All eight fits finished. The four new tickets used 1.0795 exclusive GPU hours in total. Loop times were 286–294 seconds at 11M and 664–668 at 38M. CPU verification and evaluation used 24,189.13 CPU seconds before the report and second panel.

| Model | Dev action NLL | Applicable | Changed | Strict | Extra |
|---|---|---|---|---|---|
| 11M broad | .657 / .661 | 97 / 67 | 81 / 56 | 30 / 16 | 6 / 3 |
| 11M fixed | .665 / .660 | 91 / 62 | 74 / 47 | 26 / 22 | 3 / 3 |
| 11M expanded | .665 / .654 | 67 / 59 | 50 / 49 | 20 / 17 | 2 / 1 |
| 38M broad | .631 / .628 | 91 / 81 | 67 / 67 | 31 / 25 | 6 / 4 |
| 38M fixed | .626 / .627 | 81 / 80 | 64 / 65 | 29 / 24 | 5 / 3 |
| 38M expanded | .624 / .624 | 91 / 87 | 70 / 70 | 32 / 26 | 6 / 4 |

For the expanded data the 38M models gained 24 / 28 applicable actions, 12 / 9 verified proofs and 4 / 3 extras over the 11M models. Both applicability intervals and one strict interval excluded zero. Neither extra interval excluded zero. Relative to the fixed mixture, the smaller models lost 6 / 5 strict completions and the larger gained 3 / 2. Relative to E23 broad, 38M gained only one strict proof at each seed and zero additional coverage. A strong width contrast in one curriculum can arise from a poor smaller control.

Clipping remained markedly width dependent. At 38M the supervised tail clipped 69–76% of steps with kernel text compared to 74–83% on broad. At 11M these ranges were 5–7% and 8–9%. Given the E21b trade-off, clipping alone is insufficient to select a parameterization. The rate grid was transferred from E20. Optimal rates per mixture remain unknown.

## Second panel and width interaction

The same four expanded fits were evaluated on E27's additional 512 roots. The original advantage shrank. At both seeds 38M had more applicable actions and strict proofs than 11M, while producing one fewer proof beyond controls. Against its own E23 broad reference it lost three strict proofs at both seeds.

| Model | Applicable | Changed | Direct | Strict | Extra |
|---|---|---|---|---|---|
| 11M fixed | 97 / 69 | 76 / 58 | 16 / 6 | 32 / 17 | 4 / 1 |
| 11M expanded | 87 / 65 | 73 / 56 | 8 / 6 | 20 / 20 | 1 / 2 |
| 38M fixed | 86 / 80 | 71 / 67 | 10 / 8 | 25 / 24 | 2 / 3 |
| 38M expanded | 95 / 79 | 82 / 68 | 9 / 8 | 25 / 21 | 0 / 1 |

For each site compute (38M − 11M on expanded) − (38M − 11M on fixed) and resample entire files jointly 3,000 times. The width gap in applicability increased by 34 / 10 on the main panel and 19 / 3 on the additional panel. Only the first interval excluded zero. Strict differences in differences were +9 / +7 and +12 / −6, with intervals [−.39,4.00], [−1.57,4.29], [0,4.91] and [−3.24,.91] percentage points. Extra differences were +2 / +3 and +1 / −3. None of those strict or extra intervals excluded zero. The paired analysis validates the original counts before forming the contrasts. Reproduce via `THREADS=1 CORES=10 bash track_d/cpu.sh track_d.kernel_interaction`.

**Decision.** There is evidence that the expanded mix favors width for intermediate actions, conditional on the choice of rates and smaller reference. The data do not support a reliable benefit in proof coverage from adding kernel text or increasing the text pool. A weaker 11M reference explains part of the apparent interaction. Keep repeated formal source as a simpler reference. Do not count all 44.35M kernel positions as effective replacements for new mathematics.
