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

## Amendment (2026-12-28 20:01 CET, after the microbenchmark, before any parity or throughput result)

**Stage 2 gains a third arm, `batg`:** the batched server with CUDA graphs. It covers N = 1, 4 and 16 with the same 15-minute window protocol. The microbenchmark (below) shows graphs matter even at N = 1.
- **Graphs parity:** `batg` must reproduce `bat`'s search trees (solved, proof, expansions, root candidates) on every theorem both arms complete. The theorems, order and seeds are the same, so trees should match exactly.
- **Budget:** the Stage 2 ticket grows from 2.0 to 2.6 GPU-h. Expected total use stays ≤ 6 GPU-h, inside the 8 GPU-h cap.
- **Nothing else changes.**

## Stage 0 result (CPU, fp32): PASS
- **C1:** max abs logit diff **2.1e-5** over 603 decoded positions (3 concurrent requests; prompt lengths 271/290/290). Limit 1e-4.
- **C2:** the request alone vs among 2 others gives **identical** rows and log-probs (max diff 0.0).
- **End-to-end CPU smoke:** server plus one m4_search client, 10 panel searches at 3 expansions, no errors.

## Microbenchmark (GPU bf16, pure decoding, no Lean; 45 s per point; k = 8 rows per request, up to 160 tokens)

| concurrent requests N | tactics/s, no graphs | tactics/s, CUDA graphs | decode steps/s, no graphs / graphs |
|---:|---:|---:|---:|
| 1 | 22.9 | 109.7 | 279 / 1,403 |
| 4 | 85.0 | 312.4 | 274 / 994 |
| 16 | 307.0 | 510.0 | 245 / 408 |
| 64 | 574.5 | 619.9 | 115 / 124 |

**Reading:**
- Without graphs, one decoding step costs about 3.6 ms whatever the batch size up to 16 rows × requests (launch-bound). Batching 16 searches gives **13.4×** the tactic rate of one.
- CUDA graphs remove most launch overhead: **4.8×** at N = 1, 1.7× at N = 16.
- At N = 64 both converge near 600 tactics/s. Compute and attention over T_max now dominate, so the gain from graphs shrinks with N.

## Stage 1 result (2026-12-28 20:48 CET): P1 FAILS as frozen; P2 passes

**P1 (frozen b2-kvparity criterion), batched with 16 clients vs the 24 Dec kv-off reference, 192 theorems × seeds 51 and 52:**

| | sd 51 | sd 52 | mean |
|---|---:|---:|---:|
| verified solves, reference (kv off) | 25 | 25 | 25.0 |
| verified solves, batched | 26 | 25 | 25.5 |

- **Solve parity holds:** mean Δ = **+0.5**, within ±4.
- **Greedy-root identity fails:** `root_cands[0]` is identical on **120 / 384 = 31.2%** of theorem-runs, below the 90% threshold.
- **Verdict under the frozen rule: P1 FAILS.** The criterion is not changed and the path is not recommended on the basis of this stage.

**Diagnosis:**
- **What the metric actually measures.** The 24 Dec analysis defines the greedy root as `root_cands[0]`, the top-log-prob candidate after de-duplication across all 8 rows. It is usually a sampled row, not the greedy row 0. The metric therefore measures whether two runs drew the *same random samples*. kv on vs off passed (94.8%) because both consumed the same global RNG stream.
- **Reference against itself.** The batched path deliberately uses per-request Gumbel sampling, a different random stream, so that a search's samples do not depend on its batch-mates. The reference compared with **itself** at seeds 51 vs 52 gives **55 / 192 = 28.6%** on the same metric. The batched path (31.2%) is at the level of a change of sampling seed.
- **Shared candidates.** 152 / 192 theorems share at least one root candidate between the reference and batched runs.
- **Conclusion.** With a sampler that does not reproduce the reference RNG stream, the frozen operationalisation cannot pass. The failure reflects the sampler change, not a decoding error. Logit agreement (C1) and solve parity both hold.

**Declared diagnostic** (not a re-test of P1): does the batched path reproduce the reference **greedy row** exactly? For all 200 panel root goals, k = 1 greedy decode via the reference `Policy.sample` vs the batched Engine (128 rows, 16 concurrent), on GPU bf16 (`scripts/bdec_greedy_diag.py`, gpucoord ticket bdec-greedydiag, ≤ 0.3 h). A CPU fp32 pre-check on 12 goals: **12 / 12 identical**. Plum decides whether a greedy-row criterion replaces root_cands[0] for any later adoption.

**P2 (identical trees under per-search seeding), batched with 1 client vs 16 clients, seed 51:** **38 / 38 theorems identical** in solved flag, proof, expansions, root candidates and verification. **PASS.**

**Search time per theorem** (only indicative; Stage 2 measures throughput properly):
- batched with 16 clients: 20.7 s;
- reference: 97.8 s, but with 40 processes sharing the card on 24 Dec, so the two are not comparable.

## Greedy-row diagnostic (declared after P1; not a re-test of P1)

- **Setup:** k = 1 greedy decode of all 200 `sel_panel2` root goals on GPU bf16, through the reference `Policy.sample` and through the batched Engine (128 rows, 16 concurrent).
- **Result:** **179 / 200 identical (89.5%)**.
  - Of the 21 mismatches, 4 involve an invalid (empty) output on one side (reference 22 empty in all, batched 24).
  - The other 17 share a prefix (median 23 characters) and then diverge.
- **fp32 arbiter:** the reference path re-decoded on CPU in fp32 for the 21 mismatched goals sides with the reference 7 times, with the batched path 9 times, and with neither 5 times.
- **Reading:** the mismatches are bf16 near-ties. Different kernels, i.e. a batched masked attention over a static KV table against a per-request forward, flip the argmax where two tokens are almost tied. Neither path is closer to fp32 than the other. This agrees with C1 (fp32 logits within 2.1e-5) and the 12/12 CPU fp32 pre-check.
- **Decision input for Plum:** a greedy-row criterion for adoption would need a tolerance for bf16 ties, or an fp32 tie-break. As frozen, P1 stays failed.

## Stage 2 result (2026-12-28 23:10 CET): throughput

**Protocol as run, and its deviation from the frozen text:**
- The frozen text says: "a fixed 48-theorem subset … completed searches / wall time from first start to last finish".
- `scripts/bdec_gpu.sh` (written before any throughput result, and referred to as "the same 15-minute window protocol" in the 20:01 amendment) instead ran **fixed 900 s windows on the full 192-theorem panel**, with N processes owning files[i::N] and counting completed searches.
- Where an arm finished the whole panel inside the window, the count is censored at 192. For those cells the frozen definition is used: **192 / (time from start to last finish)**. Cells marked † are censored.

| N concurrent | reference (kv off) | batched `bat` | batched + CUDA graphs `batg` | `bat` / ref | `batg` / ref |
|---:|---:|---:|---:|---:|---:|
| 1 | 196 / card-h (49 in 900 s) | 144 (36) | 308 (77) | 0.73 | **1.57** |
| 4 | 656 (164) | 624 (156) | 823† (192 in 840 s) | 0.95 | **1.25** |
| 16 | 789† (192 in 876 s) | 1,070† (192 in 646 s) | 1,261† (192 in 548 s) | 1.36 | **1.60** |

- **Headline (frozen: the ratio at 16 concurrent searches):** batched / reference = **1.36×**, and **1.60×** with CUDA graphs.
- **Graphs parity (amendment):** `batg` reproduces `bat`'s trees on every common theorem: N = 1: 36 / 36; N = 4: 156 / 156; N = 16: 191 / 191 (re-run and original alike). Solves are 32 = 32 at N = 16.
- **Re-run of `batg` N = 16:**
  - The original window (22:32–22:47) overlapped a memory-heavy CPU job of mine and the 22:40 machine OOM. Its last result landed after the OOM began.
  - It was re-run alone at 22:51 (`rethru`, 0.25 GPU-h) into a separate directory; the original is kept.
  - Original span 573 s, re-run 548 s. The re-run is the reported value.
- **Reading:**
  - **Lean, not decoding, bounds search throughput here.** The decoder alone speeds up 13–20× from batching and graphs (microbenchmark), but whole searches gain only 1.3–1.6×.
  - Without graphs, batching *loses* at N ≤ 4: one request waits for a decode step of the shared table.
  - With graphs, batching wins at every N.
  - At N = 16 the spans are set by the slowest shard. The shard assignment is identical across arms, so the ratio compares like with like, but it is tail-sensitive.
- **Scope:**
  - one 5M checkpoint, the B2 panel, swart's single card;
  - nothing here measures the 42M Programme C models;
  - with P1 failed as frozen, the path is **not recommended** under this design; adoption, and any revised parity criterion, are Plum's decision.

**Compute:** 3.18 GPU-h in total (bench 0.10, parity 0.53, throughput 2.27, re-run 0.25, greedy diagnostics 0.03), against the ≤ 8 GPU-h cap. Ledger rows are in `B2_ledger.tsv`, tagged `bdec`.
