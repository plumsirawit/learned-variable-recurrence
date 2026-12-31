# What a 1B campaign would require

**Decision on 20 December 2026 — do not allocate this campaign.** The largest unresolved dependency is accessible, diverse supervision that transfers to verified proofs. Even a successful 114M systems demonstration would leave this question open. All figures here are planning arithmetic. No 1B model was instantiated, no acquisition started and no resources reserved.

## One illustrative run

Use the current decoder family only to set dimensions. A tied 543-symbol vocabulary, width 2,048, 16 heads, 20 layers and SwiGLU width 5,376 give 997,343,232 parameters. Assume context up to 2,048, random initialization and one recipe. A different tokenizer changes both positions per proof and parameter count. A teacher-assisted run would still be randomly initialized. Report it separately from the teacher-free control.

The [compute-optimal training study](https://arxiv.org/abs/2203.15556) motivates evaluating data and parameters together. Its language-model optimum cannot specify a character-level proof curriculum. Use 20B dense positions as a sensitivity case. Sweep the budget **on paper** at 2B, 5B and 20B. The [data-constrained study](https://arxiv.org/abs/2305.16264) motivates reporting repeats, and [PACT](https://arxiv.org/abs/2102.06203) motivates testing whether alternative views actually transfer. Neither establishes a conversion between duplicate text and new mathematics.

| Stage | Basis | Faster GPU h | Middle GPU h | Slower GPU h |
|---|---|---:|---:|---:|
| Acquisition and screening | Separate CPU, storage and rights gate below | 0 | 0 | 0 |
| Formal and mathematical pretraining | 20B dense positions | 604.5 | 949.9 | 1,846.9 |
| Human SFT | 500M padded positions | 15.1 | 23.7 | 46.2 |
| Teacher inference | 800k local short proposals | 22.4 | 44.7 | 89.4 |
| Verified distillation updates | 250M padded positions, conditional | 7.6 | 11.9 | 23.1 |
| Student proof acquisition | 800k proposals averaging 64 generated tokens | 5.7 | 11.9 | 28.4 |
| Expert iteration updates | 250M padded positions, conditional | 7.6 | 11.9 | 23.1 |
| Evaluation | Two systems on two panels of 2,048 theorems, 2,048 generated tokens apiece | 1.9 | 3.9 | 9.3 |
| Rate calibration and short rehearsals | 10% of fitting | 63.5 | 99.7 | 193.9 |
| Interruptions and recovery | 15% of GPU subtotal | 109.2 | 173.6 | 339.1 |
| **Total exclusive GPU hours** | Before additional data collection or replication | **837** | **1,331** | **2,599** |
| Single-device days | Continuous availability | 34.9 | 55.5 | 108.3 |

Reproduce with `THREADS=1 CORES=14 bash track_d/cpu.sh track_d.campaign_cost` from the engineering clone. The 21B padded training positions cost about 1.257 × 10²⁰ FLOPs by 6ND. Effective rates of 55 / 35 / 18 TFLOP/s imply 9,191 / 5,849 / 3,008 positions/s. Shorter 512-position fits at 11M and 38M reached around 31–55 effective TFLOP/s. Longer attention, memory traffic and recomputation can push target efficiency below this range. Each additional billion training positions costs 30.2 / 47.5 / 92.3 GPU hours before allowances. Thus 2B or 5B pretraining alone at the middle rate costs 95 or 237 hours. These scenarios make no prediction of theorem success.

Generation assumptions use the [E15](../training/novel.md) BFS ticket of .2289 hours per 8,192 **short greedy** actions multiplied by 1 / 2 / 4. The student and evaluation proxies are 2,500 / 1,200 / 500 generated tokens/s, with the optimistic end anchored to the much smaller E46 model. Sparse interactive batches could be considerably slower. A 27B agent or lengthy compiler dialogue needs a separate feasibility study. This table excludes full extra seed runs, the separate [demonstrator](pilot_assessment.md), RLVR, new teacher training, long-agent acquisition and pass@32 campaigns. Reuse the same dense checkpoint for paired continuations. An extra 250M human control costs another 11.9 middle hours before evaluation and allowances. A second complete student requires another fitting allocation.

## Corpus acquisition is a separate project

* [E50](../datasets/subterms.md) offers at most 210.85M screened block positions under one 12k-tail exclusion. Of new subterm window occurrences, 44.9% already occurred in older material. [E53](exposure.md) broad uses 163.64M distinct positions. At 20B those pools imply 95 or 122 average passes, with even higher repetition in some streams. A two-to-four-pass **planning constraint** would require 5–10B distinct usable positions, a gap of 4.79–9.79B even before semantic deduplication. At 2B the gap would still be 289–789M. Measure proof families, namespaces, distinct states, overlapping windows and held-out transfer separately.
* [E56](../datasets/strata.md) screened 543,520 quarantined positions from 4.31 MB in 320 files. A linear stress test for 5–10B would need roughly 40–80 GB of comparable raw text, 2.94–5.89M files, 638–1,276 elapsed fetch hours at the deliberately throttled individual request rate and 35–71 screening hours at the observed rate. There are only 20,197 files in that frame, with an estimated 32.9M lexical positions and 2.97M without Tau imports. Those millions of files are hypothetical. Use licensed immutable snapshots, grouped dependencies and cached verified imports. Re-measure net screened yield before budgeting any broad source. At two bytes per ID even packed arrays need 10–20 GB plus indices, raw snapshots, builds, lineage, duplicate screening and backups.
* E50 took 2,375 measured CPU seconds for extraction and packing of 135.67M obligation positions. A proportional 5–10B would take 24–49 CPU hours **if** comparable checked source existed. This is reformulation, with shared parent theorems. [E22](../datasets/next_cycle.md) instead implies 20–24 single-worker hours per 10k selected external full-script attempts. At 161,476 positions per 256 candidates even 250M would need roughly 396k attempts and 792–950 worker hours before additional exclusions. Environment builds, rights review and hidden contamination checks remain unpriced. Do not add these alternative yields together or treat them as a commitment.
* Retain original licenses and attribution by source, immutable tree and toolchain digests, proof and statement hashes, exclusion reason and replay status. Count normalized, unique, verified and used positions separately. Keep competition material quarantined until lineage and independent screening pass. [Goedel V3](../datasets/goedel_v3.md) supplies no admitted positions today.

## Supervision can run out before compute

The human phase alone represents about 977k slots at 512 positions per row. E53 saw about 181k distinct supervised prompts and 14.4M loss tokens per 196.6M processed positions. Preserving this density would deliver only about 36.6M human loss tokens and at least 5.4 passes if limited to those prompts. Recount for any changed packing and length distribution.

Each optional 250M phase represents about 488k such slots. Full substitution with at most four visits needs **122,071 distinct eligible rows per phase**. At E15's 562/8,192 confirmation rate, 800k teacher proposals yield about 54,883 confirmations. At 13/8,192 after stronger controls they yield only about 1,270 additional sites. Even these extrapolations ignore duplicate hits, selection shifts and correlation across draws. Eight proposals each on 100k roots cannot produce 122k distinct roots. Multiple useful states per proof or more roots would be essential.

At those historical rates reaching 122k hits would take about 1.78M or 76.9M attempts respectively, roughly 99 or 4,299 middle GPU hours for teacher generation alone. The table **does not fund this shortfall**. Use smaller conditional substitutions with matched human continuation, test independently replayable procedures, and stop when additional coverage per cost stalls. Re-estimate student success, diversity and correlation from fresh sampling independently. Never assume teacher yield for students.

## Verification, memory and recovery

For short local actions allow 2 / 3.2 / 6 CPU seconds per Lean call. Each acquisition stream at one million calls including a 25% replay allowance costs 556 / 889 / 1,667 CPU hours. At two extra checks per hit, confirmation rates above 12.5% require a larger allowance. Evaluation at 30 total calls per system and theorem adds 137 / 218 / 410 CPU hours. Combined middle cost is about 1,996 CPU hours before corpus work, at least 37 elapsed hours even at perfect 54-way utilization. Charge rejected attempts, fresh confirmations, tool calls, stranded GPU time and retries. Interactive latency and independent confirmation size can dominate. Increase evaluation cost in proportion to the [actual paired panel](../confirmation.md).

FP32 parameters, gradients and Adam moments take 14.86 GiB before activations, attention, buffers and allocator reserve. A 12-byte-per-parameter resume image takes 11.15 GiB. Old and temporary resume images plus one phase weight copy take 26.01 GiB. Reserve at least three full generations plus staging and off-device recovery storage. Profile microbatches, activation checkpointing, gradient accumulation, streamed data and exact RNG and optimizer restoration at target context before committing. No measured 1B fit on the L40S exists. Reforecast at real timings including save latency and a forced interruption. Separate authorization is required for every later scale.
