# Proposed next-cycle budget · planning only

Use one L40S at the current share, a CPU pool of at most 24 cores, private scratch, and the same split boundaries. Nothing here starts a new cycle, reserves capacity, or requests larger students. Numbers below use observed Ribeiro rates. Include queueing separately from charged GPU time.

## Acquisition and eligibility

* Keep the 184.3 MB pilot and the 18 Tau Ceti source files. The three text adapters together expose an upper bound of **132.01M** character positions across 84,284 attempts, with 106.28M body positions. These counts repeat shared preambles, include unverified attempts and exclude only known prohibited markers. The six Tau Ceti subject inventories contain 295 MB of Lean source before tracing, with unknown effective yield. Preserve license, exact dependency closure, provenance and validation boundaries.
* First additional batch could be three 100–125 MB Goedel SFT shards at the existing revision plus a small Tau dependency closure. The full 54-shard SFT source totals 6.106 GB. The measured pilot gave 27.3 MB/s inclusive of metadata and checksum work. A sustained rate of 5–20 MB/s would take 5–21 minutes for all 54. Allow 30–60 minutes with retries. Stop after the pilot if the source environment is unresolved, unique yield poor or licensing unclear. Avoid the private 105.7 GB backup transfer. One archive is explicitly evaluation-only.
* Limit new scratch to 40 GiB for source and tables plus 80 GiB provisionally for two pinned Lean environments, builds and verification caches. Measure actual dependency and cache sizes before expanding. Keep checkpoints separate, with around 0.14 / 0.46 GB per 11M / 38M FP32 AdamW training state and an extra same-sized temporary file during replacement. Provision 12 GiB for trial checkpoints, logs and receipts. No raw bulk artifacts in Git.
* Workbook and Numina took 6.35 and 41.52 seconds for 25,214 and 104,155 rows. The alternative Goedel adapter took 52.35 seconds for 32,315 rows including exact deduplication. One shard produced 17.14 MB of normalized Parquet. A linear extrapolation over 54 similar shards gives 0.79 CPU hours and about 0.93 GB of tables. Allow 2–4 CPU hours for additional joins, tokenization and the second deduplication pass. These are provisional estimates, sensitive to shard composition. Preserve source references across shards, group by environment, and deduplicate across all stages. Commodity text filtering is inexpensive relative to proof replay.
* No training on competition material until a permitted contamination procedure covers the locked sets without reading them here. Do not use PutnamBench. Keep the 501 reserves and project exclusions. Fallback to screened formal library sources and train-only artifacts. Count distinct targets, unique tokens by source position, and repetition separately before choosing the token budget. Shrink the screen if verified and eligible volume is insufficient.

## Verification pilot

Start with 256 stratified attempts by source, script length and overlap risk. Measure statement parse, elaboration, proof check, resource failures and second clean replay. Retain environment mismatches separately. The 323 restricted scalar ports took 1,462 CPU seconds including replays, about 4.53 CPU seconds per attempt or 8.04 per accepted result. Even this optimistic rate projects to 106 CPU hours for 84,284 attempts and understates long-script costs. The Docker checker additionally parses and elaborates a separate statement and starts a new process per inspection. Use measured end-to-end rates from the [comparison](checker.md) before selecting verification volume. Prioritize verified proof trajectories that supply many states per accepted proof. Prove runtime isolation and equivalence to cold checks before relying on worker reuse.

## Training and validation

The original matched v2 fits at context 512 processed 182.84M padded positions each. The BF16 loops measured 560,327 and 244,625 padded positions/s. About 60.2% of positions were nonpadding and 7.9% bore action loss. A packed language block can use almost every position. The table is an estimate using those loop rates, without allowing for larger context or different kernels.

| Work per run | 11.33M exclusive hours | 38.24M exclusive hours |
|---|---:|---:|
| 250M packed positions | .124 | .284 |
| 500M packed positions | .248 | .568 |
| 1B packed positions | .496 | 1.136 |
| 12k-step v2 imitation tail | .091 | .208 |

First compare two sizes and two paired seeds, three curricula each, with a 250M-position first phase and identical 12k-step imitation tail. About 4.24 exclusive hours for 12 fits, or 5.5 including 30% for probes, setup and interruptions. With sustained 65% share allow 8.5 elapsed hours for training. Compare action imitation, enriched proof supervision and formal pretraining. Equal padded positions do not equate supervised tokens. A matched-compute side comparison needs independent scheduling. Re-time 200–500 steps before using longer contexts. Do not truncate proof tails and count them as solved examples. At 2,048 positions 22,904 full pilot rows still exceed context.

E14 paired evaluation of six policies took 14,670 CPU seconds before the separate open-transition audit and 8,805 CPU seconds for shared automation. For 12 evaluations reserve about 12–16 CPU hours with fresh controls, plus 2–4 for independent open transitions and whole-response checks. At six dedicated workers allow 3–5 elapsed hours. Sequence matters because verification can overlap the next fit. Preserve the name heuristic, a skip-only finisher and matched independent draws. E9 measured 14,496 proposal slots in 0.0421 exclusive hours. Allow 0.25–0.5 GPU hours for 12 eight-way slates on 512 sites with larger models, then measure actual unique calls before extending. At 2–5 seconds per cold attempt the 49,152 slots could add 27–68 CPU hours, less with exact reuse, more with successful rechecks. Use a development subset first.

Budget teacher generation, replay and rejected examples separately. E11 cost 0.0461 exclusive hours for 1,024 proposals from each of a student and a teacher, plus 4,069 CPU seconds for new checks. E15 measures the larger unseen-file yield. No RL or evolution expenditure is included. A verified alternative needs enough *additional* successes over human and symbolic controls for a matched continuation test.

### Throughput update

The initial 323-case worker run required 155.02 wall seconds including one diagnostic restart, with one CPU per container. All 182 restricted local successes agreed. Five cases had unsupported syntax. The 0.48 s/attempt estimate applies only to short fixed scripts in groups with common imports. A clean isolated cold path for six attempts took 36.19 s/attempt, including separate parse and statement elaboration. For 256 similar short attempts this suggests about two minutes of worker time plus ten minutes for 16 cold checks. These are lower-complexity references. Use the full-script study to adjust the budget before scaling. The private archive manifests give target versions, so a historical replication must also budget two or more distinct builds.

### Full-script correction

The [256-port pilot](port_pilot.md) measured 776.09 seconds for statement and proof screening, about 3.03 seconds per candidate, plus 585.89 seconds for 16 fresh confirmations. This was about six times the scalar worker cost per attempt. At that mix, 10,000 candidates would take roughly 8.42 single-worker hours, with large uncertainty in long scripts and failure rates. Rechecking 5,900 successes with the isolated three-inspection helper at 36.62 s each would add about 60 single-worker hours. Six workers could fit in memory at 8 GiB resident limit each. Do not assume linear speedup. Measure I/O and shared CPU contention at two workers before scaling. Record separately the native file-mode replay cost, which does not need three inspections.
