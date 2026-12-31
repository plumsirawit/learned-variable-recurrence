# R1 · Does tying the core improve verified solves at matched initial predictions?

Frozen for methods review on 29 December 2026, before any fit or profile.
[Owner decision](https://github.com/plumsirawit/learned-variable-recurrence/blob/d2575ad3/reports/handoff/notes_from_director/2026-12-29_ribeiro_r1_r2_disposition.md)
and [Science commitments](https://github.com/plumsirawit/learned-variable-recurrence/blob/db805e95/reports/handoff/reviews/2026-12-29_ribeiro_training_science.md)
govern. **[Science review](https://github.com/plumsirawit/learned-variable-recurrence/blob/e95789e3/reports/handoff/reviews/2026-12-29_ribeiro_training_science.md) and [private input checks](STATUS.md) passed.** Amendment 1 below supersedes the original panel counting and fallback requirements.

## Frozen code and inputs

Use only the [R1 implementation](https://github.com/plumsirawit/learned-variable-recurrence/tree/d2400bb44d80d9eaccd265b45d7a7949009b73b1ed07e48b64a373c16873e57e/ribeiro_r1)
at `d2400bb44d80d9eaccd265b45d7a7949009b73b1ed07e48b64a373c16873e57e`
over [Pilot 1](https://github.com/plumsirawit/learned-variable-recurrence/blob/6b92524b/reports/science_v2/programme_c/learning_pilot1_atomic_spec.md)
at `6b92524b3d67f6e2bf59b014f2f100f647cd6f192aca8a8b60a985ad508f13e3`.
The dedicated export patches the model, decoder and instrumentation.
The Pilot 1 loader and search harness stay byte-identical. Hardware is
Ribeiro L40S, Python 3.12.12, torch 2.16.0+cu132. Record software and
environment hashes privately. No change of device or implementation
without an amendment.

- Train only on the exact historical v0.4 ALL train view, 957,632 rows,
  gzip SHA-256 beginning `0f0d2f4a89a9a17d4675`. Use the 433-character
  historical alphabet plus four special IDs. The dev ALL view has 51,537
  rows, digest beginning `efcb9133e979378f3362`, for diagnostics only.
- Require Science's private full hashes before loading. Bind views,
  vocabulary, ordered parent rows, file splits, rights, formal-only
  provenance, role grants, panel and environment to a private receipt.
  Check train membership and file disjointness. Do not regenerate a gzip
  and assume byte parity from the view code alone.
- Use only the Pilot 1 intersection of dev declarations and the frozen
  selection on file and declaration line. Check 710 unique theorems,
  245 files, 164 dev and 81 without pairs, none train. No old weights,
  miniF2F, PutnamBench, C1b, retrieval, extra data or protected queries.
  No data-dependent checkpoint choice. Private inputs and outputs stay
  isolated, with read-only sources, a separate writable root and no network.

## Four fits

Run tied seed 1, untied seed 1, untied seed 2, tied seed 2. Each starts
from its seed, independently of profiling. The only arm difference is
gradient sharing across the three applications of a two-block core.
Both have one prelude and one coda, eight executed blocks, shared affine
carry LayerNorm after each pair, width 640, ten heads, FFN 2,816 and tied
input/output embeddings. Depth is three throughout. Construct the same
four blocks, then deep-copy the core twice for the untied arm after
initialization. Optimizer state belongs to each distinct parameter.
There are 21,288,064 and 42,293,888 unique parameters respectively.
Capacity and optimizer dynamics both change. A gain cannot identify an
algorithmic mechanism. No independent dense, random-depth, D4 or LN ablation.

Use 59,852 updates of 64 draws with replacement. Keep the last 1,200
characters of newline-joined ordered goals and predict the stripped tactic
(upstream 192-character rule) plus EOS. Use AdamW (0.9, 0.95), weight decay
0.01, peak LR 0.0003, 1,000-step warmup and Pilot 1 cosine to 10%,
global norm clip 1.0, bf16 autocast, compiled blocks, apps_per_mb 16
and four length-sorted microbatches. Normalize by total supervised positions
in the whole batch. Sum tied gradients before clipping, with no rescaling.

Draw 3,830,528 indices per fit from a dedicated Python Random seeded with
the fit seed, in original view order before sorting. Hash consecutive
little-endian uint32 indices. Check cumulative equality by paired seed
at every diagnostic and require these final SHA-256 values.

| Seed | Row stream |
| --- | --- |
| 1 | `a85a17817819acd880237d7b35dd09a87b8e807287af0e90d64aab96104f6b82` |
| 2 | `f3d1bafb20aa2dbd1ba8e27330294c26daf7e2288ee1d654d453105fdfed15ee` |

## Checks and commands

From a clean export of the pinned R1 code with the Pilot 1 commit available,
set PY to the pinned interpreter and EXPORT to a fresh private directory.
These CPU checks use synthetic tensors and generated indices only.

```bash
bash ribeiro_r1/prepare.sh "$EXPORT"
CUDA_VISIBLE_DEVICES='' OMP_NUM_THREADS=2 "$PY" -IB ribeiro_r1/check.py "$EXPORT/scripts"
"$PY" -IB ribeiro_r1/test_analysis.py
```

Require exactly equal fp32 initial logits and matching logical weights
for each seed. Check embedding alias, unique core storage, eight applications,
three carry normalizations and all parameter gradients on a masked batch.
Compare pre-clip tied gradients to the sum of three copy gradients,
other gradients one to one, absolute tolerance 2e-6 and relative 1e-5.
Check cached prompt and continuation against full inference at absolute
2e-5 and relative 1e-5, including after perturbing only the third pair.
The synthetic test uses no optimizer. Recheck finite losses and identical
row counts and position totals at runtime. Record peak memory, optimizer
milliseconds, mean pre-clip norm, clipping frequency, padded, non-padding
and supervised positions, elapsed and CPU seconds.

After review and the release checks, use these command templates inside
the isolated Pilot 1 namespace. ROOT is the upstream virtual mount root.
ARM is tied or untied, SEED is 1 or 2 and SHARD is 0 through 4.
Use one fresh output per run with the pinned vocabulary staged. The
profile command alone is permitted before the budget decision.

```bash
"$PY" -I "$EXPORT/scripts/lp_train.py" "$("$PY" -I ribeiro_r1/config.py "$ARM" 1 --profile)"
"$PY" -I "$EXPORT/scripts/lp_train.py" "$("$PY" -I ribeiro_r1/config.py "$ARM" "$SEED")"
LVR_CUDA_BLOCKING=1 "$PY" -I "$EXPORT/scripts/m4_search.py" "$("$PY" -I ribeiro_r1/config.py "$ARM" "$SEED" --shard "$SHARD" --root "$ROOT")"
"$PY" -IB ribeiro_r1/analyze.py "$PANEL" "$SEARCH"
```

## Profiling and hard stops

V/N have priority. Use the shared lock and voluntary handoff per
`ee5e3b17`. Charge the entire lock interval and summed CPU time of all
children including preparation, compilation, failures, probes, scoring
and analysis. Hard cumulative limits are **12 GPU-hours and 40 core-hours**
on Ribeiro through 31 December at the latest. Set each runtime and CPU
limit below the remaining authorization and monitor cumulative charges.
Stop on any isolation, provenance, split, parity or nonfinite failure,
or if the projection exceeds either cap or the authorized time. No
borrowing, automatic retries, reduced panel or one-seed substitute.

Profile 300 updates of each arm at seed 1, with the full schedule and fresh
optimizer. Discard both profiles. No checkpoint or proof evaluation from
a profile. Use steps 101–300 for each arm's steady seconds per update,
record startup through step 100, and charge 59,752 further updates per
fit. Add 12 subsequent diagnostic rounds per fit, each reserved at twice
the slower measured paired NLL probe duration for extra upstream diagnostics.
Include CPU from child processes and actual profile charges. For the first
projection reserve 3.5 GPU-hours and at least 25 core-seconds × 2,840
searches (19.73 core-hours rounded up) from Swart's estimates, and 0.25
core-hours for remaining accounting. These search rates are assumptions.
Post the projection before fitting. Reforecast after each fit. Once all
four finals exist, use the first 100 completed panel searches in aggregate
to reforecast the search wave using throughput and summed CPU, retaining
all results. Freeze the first wave as all four runs, five shards per run,
96 GiB limit per run, subject to available host memory. If unsafe, stop
and report. Do not use performance outcomes to change this schedule.

## Endpoint and interpretation

Evaluate only update 59,852 from each fit. Use Lean v4.37.0-rc2, Mathlib
`0c200c9b`, REPL `7cd717a`, Pilot 1 S3 prefix states and restart guard,
re-expansion penalty 2, seed 11, temperature 1, eight candidates, KV
decoding, newline join, 160 Lean calls including replay, 600 seconds per
theorem, 10 seconds per tactic. Require independent cold verification.
Check actual prefix coverage including restarts. A fallback, duplicate,
missing or extra row blocks the primary comparison pending review.
Report calls, search solves, verification losses and time cuts. The
script's clock count is a proxy based on elapsed time rounded to 0.1 s.

Use the [shared analysis](../handoff/proposals/2026-12-29_ribeiro_training.md#analysis).
Subtract untied from tied verified indicators, average both seeds within
each theorem, then average theorems equally. Draw 245 files with replacement
10,000 times from sorted file keys with Python Random(20261229), keeping
the two seeds and both arms together. Divide by sampled theorem multiplicity
on every draw. Use nearest-rank 2.5% and 97.5% endpoints. Report per-seed
gains and losses, leave-one-file-out range and secondary exact two-sided
McNemar over 1,420 pairs. The pooled test ignores within-file and repeated
theorem dependence. It cannot override the primary interval.

Recommend replication only if both seed differences and the lower interval
endpoint are strictly positive. Otherwise report uncertainty or harm.
The interval conditions on two seeds. Effects below roughly three percentage
points may go unresolved. Reusing this panel makes the study exploratory.

At step 0, each 5,000 steps and the final step, measure mean NLL per
supervised character including EOS and dev minus train gap. Sample 2,000
rows without replacement separately from each file-disjoint ALL view,
each with a fresh Random(7). Freeze row-to-file commitments before fitting.
Use the instrumented 16-row batches for both series. Retain upstream dev
logs separately. A smaller gap from worse train loss alone is weak evidence.
No premise strata without reliable pre-existing bindings. No diagnostic
enters the primary decision.

## Amendment 1 · Searchable panel and prefix coverage

30 December 2026 CET · **[Director agreed before profiling](https://github.com/plumsirawit/learned-variable-recurrence/blob/fa0d84c8/reports/handoff/notes_from_director/2026-12-29_ribeiro_r1_r2_disposition.md).**
[Science's clarification](https://github.com/plumsirawit/learned-variable-recurrence/blob/d53c9708/reports/handoff/reviews/2026-12-29_ribeiro_training_science.md)
identifies the fixed reference from 78 complete prior evaluations.
The 800-candidate list spans 245 files. Its **710 searchable keys span
231 files**, including 23 fixed v1 fallbacks in 20 files. Exactly 687
keys use reconstructed prefixes. Earlier counts in this document
conflated candidate and searchable files.

Retain the full 710 for the primary contrast and bootstrap
231 files per draw. Use the same cold verifier. Require identical start
modes across all cells and equality to both private Science digests
before analysis. Unexpected or missing fallback, missing row, duplicate
or extra key stops the comparison. Report the 687 direct-prefix rows
separately, resampling their represented files. That sensitivity cannot
trigger replication. The fallback check establishes consistency across
models, without asserting equivalence of the two Lean environments.

Keep all training, search and budget settings pinned. Replace only the
analysis entry point with [the coverage-aware analyzer](https://github.com/plumsirawit/learned-variable-recurrence/tree/6846fa864d3f3df589dc351bb118886cfb17bfd1c8ab22eafac0021f1d80f464/ribeiro_r1)
at `6846fa864d3f3df589dc351bb118886cfb17bfd1c8ab22eafac0021f1d80f464`.
CANDIDATES contains the 800 candidate keys with declaration names.
ROSTER and FALLBACKS are the two outcome-free reference lists.

```bash
"$PY" -IB ribeiro_r1/panel.py "$CANDIDATES" "$ROSTER" "$FALLBACKS" "$SEARCH"
```
