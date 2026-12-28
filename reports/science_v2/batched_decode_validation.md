# Batched decoding across concurrent searches: design (frozen 2026-12-28 19:48 CET, before any code or GPU run)

**Authority:** director note 1da57b6 (28 Dec, on Plum's authorization).
- Science builds and measures, on swart's GPU, an opt-in batched decoding path. Default is off.
- No effect on the running Programme C evaluation: no Programme C checkpoints, no new benchmark material, no contact with Zahedi's workers or GPUs.
- Plum decides on any later adoption.

**Motivation:**
- The evaluation is bound by small-batch decoding. Lean is about 3% of search time, and per-card throughput is nearly flat in the number of worker processes (Zahedi check-in 595).
- KV caching cut FLOPs but not kernel launches: no GPU speedup at 5M (kv_decode_validation.md, 24 Dec).
- Hypothesis: sampling the k rows of many concurrent searches in **one model call per decoding step per card** raises searches per card-hour substantially.

## Code (opt-in; frozen runs unchanged)

`scripts/batched_decode.py` is a decode server, one process per card. It holds one model copy and serves many search processes over a Unix socket.

- **Static slot table:**
  - a preallocated KV buffer (rows × block applications × heads × T_max × head dim);
  - each request occupies k rows for its own length;
  - attention is masked per row, and RoPE uses per-row positions.
- **Prefill:** each request's prompt is encoded once at batch 1 and broadcast to its k rows (as in `kv_decode.py`).
- **Decode step:** every active row of every request goes through one forward call. Row count and T_max are fixed, which keeps shapes static, so CUDA graphs are an option to test.
- **Seeded sampling per search:**
  - The client derives a request seed from the existing per-theorem seed (crc32 of sample_seed | file | decl) and the call index within that search.
  - The server draws that request's uniform noise from its own `torch.Generator` and samples by Gumbel-max, `argmax(logits / temp + Gumbel)`. That is the same distribution as multinomial sampling.
  - Row 0 stays greedy.
  - Samples therefore depend only on the request, never on which other requests share the batch.
- **Client:** the `m4_search.py` spec flag `"batched": "<socket>"` (default absent) routes `Policy.sample` to the server. Every other search component is unchanged.
- **Scope:** dense and R-LN families only. Structure-masked (G4) and pointer policies are not supported.

## Inputs (only what is already on swart)

- Checkpoint: B2-lineage 5M D4 s1, `runs_m4/sv2c0_D4_lr0.001_s1`, the one used for b2-kvparity.
- Panel: `sel_panel2` (200 train-split theorems outside all collection pools; 192 searchable). No dev, test or benchmark data.
- Search: S3, k 8, temp 1, 32 expansions, 10 s tactic timeout, 1,800 s theorem clock, prefix states, restart guard, re-expansion 2. The same spec as b2-kvparity.

## Checks and criteria

**Stage 0, CPU in fp32 (must pass before any GPU use):**
- **C1, logits:** server forward with 3 concurrent requests of different lengths vs the full-recompute model forward, 40 decoded positions each. Max abs logit diff ≤ 1e-4.
- **C2, batch independence:** a request served alone and the same request served among 2 others give identical sampled rows and log-probs.

**Stage 1, GPU bf16 parity (frozen b2-kvparity criterion):**
- Batched path with 16 concurrent search clients, full panel, sample seeds 51 and 52.
- Reference: the existing 24 Dec kv-off runs (`runs_b2/kvpar/kvfalse_sd51`, `_sd52`; 25 and 25 solves of 192). `m4_search.py` and `train_tacgen.py` are unchanged since then (git log). This reuse saves about 0.35 GPU-h.
- **P1 passes iff:**
  - |mean solve Δ (batched − reference) over the 2 seeds| ≤ 4 of 200; and
  - the greedy root candidate is identical on ≥ 90% of theorem-runs.
- **P2, identical trees under per-search seeding:** batched with 16 clients vs batched with 1 client, same seeds, on a fixed 24-theorem subset (the first file-shard of the panel).
  - Required: per-theorem identical solved flag, proof, expansions and root candidates.
  - Any mismatch is reported with its cause. A Lean timeout difference is a harness nondeterminism, not a decoding one.

**Stage 2, throughput (same card, same panel subset, same spec):**
- Searches per card-hour at **1, 4 and 16 concurrent searches** for:
  - (a) the current unbatched reference: N independent `m4_search.py` processes, kv off;
  - (b) the batched server with N clients.
- Workload: the same fixed 48-theorem subset for every configuration, sharded over the N processes. Throughput = completed searches / wall time from first start to last finish.
- Also reported: a pure-decode microbenchmark (no Lean), with and without CUDA graphs if implemented, giving tactics sampled per second at 1, 4, 16 and 64 concurrent requests.
- Lean runs on separate cores; N ≤ 16 processes on a 128-core host.
- GPU use is serialised through gpucoord. swart's card is otherwise idle.

## Budget, stop rules and decision

- **Budget:** ≤ 8 GPU-h on swart in total (planned about 3–4: Stage 1 about 1.5, Stage 2 about 1.5, microbenchmark under 0.3), within swart's CPU allocation. Ledger rows go in reports/science_v2/B2_ledger.tsv, tagged `bdec`.
- **Stop rules:**
  - Stage 0 failure: fix on CPU, with no GPU use until it passes.
  - P1 failure: report it; the path is not recommended. No tuning of the criterion.
  - Budget reached: stop and report what is measured.
- **Report:** this file, by 30 Dec. The headline number is the batched / reference searches-per-card-hour ratio at 16 concurrent searches, together with the parity results.
  - The result says nothing about the 42M Programme C models without a separate measurement.
  - Adoption is Plum's decision.
