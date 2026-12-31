# D1-E5 · first paired scale screen

**Freeze 19 December 05:02 UTC.** E4 lexical top-1 closes four additional roots on the first 192; H adds zero across eight draws and the final S result is pending. The decoder frequently proposes invalid names. Instead of asking only whether it can emit rare spellings, give every checkpoint exactly the same retrieved human actions and ask whether a larger model selects more useful ones. Keep generation separate. This is an exploratory size screen, no architectural novelty claim.

## Arms and cost

Random initialization, existing human-only 192-byte recipe with byte-average cross entropy. Use seed 17, AdamW, batch 16, two microbatches. Same train pool and sampling seed. Two peak learning rates per arm, 0.0003 and 0.001. Same 200-update warmup and cosine to 10% over the respective run. Rerun the 2M reference with the current training implementation. No other tuning. No formal evaluation used for tuning except the development diagnostics below.

| Arm | Parameters | Updates | Comparison |
|---|---:|---:|---|
| small | 2,263,680 | 4,000 | same draws as pilot |
| pilot | 11,240,320 | 4,000 | 4.97× capacity, same 259 byte/control symbols |
| long | 2,263,680 | 20,000 | approximately matched padded 6ND to pilot, higher repetition |

All arms use context 256, tied embeddings, head counts 6 or 8. Report realized nonpadding, target and padded positions, parameter and embedding counts, CPU work and wall time. The matched estimate omits attention score work. Update count, data and schedule differ for long. Compare small vs pilot for data, long vs pilot for compute. No conclusions at other scales. Budget ceiling six runs under the current CPU profile, checkpoint each 100 updates or four minutes. No 30M or larger run based only on NLL.

## Panels and endpoints

Use the same screened direct Mathlib dev order. Indices 288–799 are calibration only. Before freeze we counted 362 eligible targets out of these 512 by matching file, declaration line, first goal, and ≤63 target bytes. Select the lower summed target NLL per byte including EOS at the final checkpoint. Tie goes to lower lr. Record all six.

Indices 800–1311 form a separate 512-root development measurement. No tuning on this panel. Different roots may share files. Use fresh prefix verification for aesop and grind. On every miss collect eight unique lexical suggestions as in E4. Preserve their ranks. Score each list by exact conditional sequence log probability including EOS under the dev-selected checkpoints. Report top 1/2/4/8 coverage over all 512, gains and losses against original order and expected random order. The total support at 8 is identical by construction. Report volume, generation and verification work, repeated candidates and union coverage independently. Rank-only accuracy is not a generator score. Also check the greedy unconstrained proposal from each selected checkpoint on residual roots if feasible, with the same conservative grammar. Report unsupported outputs as failures. No direct comparison with test pass rates.

### Infrastructure sensitivity

One of 512 roots (local index 449) repeatedly reported thread creation failure at the 24 GiB process address-space limit. These slots remain failures in the main screen. All ten shared actions on that root replayed at 32 GiB with ordinary elaboration or tactic errors. No change to the verified support. There was no system-wide thread or RAM shortage evident at the subsequent host inspection. Use 32 GiB for E9 under a separate worker cap.

## Realized budgets

All six CPU fits finished, 111,338 CPU seconds (30.93 core hours) including process and checkpoint overhead. The long run used 0.69% more proxy compute than pilot. Single seed, with shared initial draws and model family. The long arm sees an average 4.54 nominal passes including resampling, versus 0.91 in the shorter arms.

| Arm | Embedding parameters | Target tokens | Nonpadding | Padded | Padded 6ND PFLOP | Nonpadding/s at 3e-4 / 1e-3 |
|---|---:|---:|---:|---:|---:|---:|
| small | 49,728 | 1,711,308 | 12,497,309 | 14,458,288 | 0.1964 | 11,530 / 10,148 |
| pilot | 82,880 | 1,711,308 | 12,497,309 | 14,458,288 | 0.9751 | 2,995 / 2,862 |
| long | 49,728 | 8,548,762 | 62,452,474 | 72,287,928 | 0.9818 | 11,341 / 10,480 |

In-loop rates use five CPU threads. End-to-end times are in the ledger. The E5 support shared by E6–E9 took 11,400 CPU seconds. The 1,024 initial checks yielded 69 verified slots on 59 roots. All 3,624 residual lexical calls yielded nine verified slots on five more roots. The verifier spent 2,555 and 8,893 summed seconds respectively, plus 19 seconds of retrieval. The eight-call lexical expansion therefore cost about 1,779 summed check seconds per extra proof. A cheaper early-stop policy should be measured separately.

## Measurement

| Arm | Calibration at 3e-4 / 1e-3 | Chosen | Ranked total at 1 / 2 / 4 / 8 | Greedy gains over 59 | Unsupported / failed Lean | Greedy tokens | Decode / check CPU s |
|---|---|---|---|---:|---|---:|---|
| small | 1.1525 / 1.1579 | 3e-4 | 61 / 62 / 64 / 64 | 0 | 57 / 396 | 12,508 | 360 / 1,000 |
| pilot | 1.0607 / 0.9884 | 1e-3 | 61 / 62 / 64 / 64 | 0 | 80 / 373 | 12,981 | 1,343 / 931 |
| long | 0.8305 / 0.8788 | 3e-4 | 60 / 62 / 64 / 64 | 1 | 149 / 303 | 13,553 | 388 / 711 |

Per-byte NLL on 11,115 calibration positions including end markers. At the same data budget the pilot improved NLL by 14.2% relative to small. At approximately matched 6ND the longer small run improved NLL by another 16.0% relative to pilot. The training schedule, label exposures and update count differ between the latter arms.

Lexical order without model scoring reached 63/63/63/64 of 512. Uniformly random order would give an expected 60.13/61.11/62.64/64 on this support. Small and pilot each gained one and lost three against lexical at one call, long gained zero and lost three. Neural reranking added 89, 367 and 88 CPU seconds, respectively. The extra fourth-call solve only changes which prefix reaches a proof already available in the eight-slot pool.

The sole greedy success from long was a simplification outside the lexical pool and passed independent replay. One paired discordance between long and pilot gives exact two-sided p=1. The difference cannot justify a scale change. Additional repetition helped predict labels in this regime. Evidence for improving verified coverage remains weak.
