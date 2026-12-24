# KV-cached decoding for search: CPU validation (2026-12-23 15:25)

**Code:** `scripts/kv_decode.py`, used through the `m4_search.py` spec flag `"kv": true` (default off, so every
frozen run is unchanged).
- The shared prompt is encoded once and broadcast to the k rows.
- Each step then runs one token per row against cached keys and values.
- It covers the dense and recurrent families (loop, loop+LN). Structure-masked (G4) and pointer policies fall back
  to the old path.

| check (CPU, fp32) | result |
|---|---|
| teacher-forced logits vs full recompute, 40 decoded positions per goal | max abs diff 1.6e-5 (D4), 1.6e-5 (R), 1.1e-5 (R-LN) |
| k = 8 sampled rows with the same generator state | identical: D4 5/5 goals, R 3/3, R-LN 2/2 |
| decode-only speed | 52× (D4), 61× (R), 49× (R-LN) |
| **full S3 search**, D4 s1, 2 train theorems, 8 expansions, sample seed 51 | **identical** root candidates, candidate counts and outcomes; per-theorem search time 216.8 → 8.5 s and 475.0 → 12.3 s (25–39×); the only differing stat is Lean time (noise) |
| process wall time, including Lean file setup | 782 s → 112 s |

**Scope:**
- On the GPU the old path runs under bf16 autocast. Cached and recomputed attention round differently there, so
  samples are **not** bit-identical.
- Use `kv` only for new experiments whose arms and baselines all use it; never inside a frozen comparison.
- A GPU bf16 check (agreement rate of candidate sets, solve-rate parity on a panel) should precede the first such
  use.
- GPU speedup is untested. The GPU parallelises the recompute, so expect less than the CPU factor, but the work drops
  from O(T²) per step to O(T).

## GPU bf16 parity check (frozen 2026-12-24 03:55, before running)

**Design:** scripts/kv_gpu_parity.sh, gpucoord ticket b2-kvparity (≤ 1.5 h).
- Model and panel: D4 s1 base on sel_panel2 (200 train-split theorems outside all collection pools; no dev or test
  data).
- Search: S3 k 8, 32 expansions, sample seeds 51 and 52, kv off vs on: 4 runs.

**Parity passes if both hold:**
- |mean solve Δ (on − off) over the 2 seeds| ≤ 4 of 200;
- the greedy root candidate (row 0) is identical on ≥ 90% of theorems.

Speed (search time per theorem) is reported.

**If it passes**, `kv` may be used in new experiments whose every arm uses it, for example B2 Phase II.
**If it fails**, `kv` stays CPU-only.

### Result (2026-12-24 05:55): parity PASSES; no GPU speedup at 5M

**Coverage:** 192 of the 200 panel theorems were searched in each run, the same 192 as in Phase I selection (the
other 8 are filtered by the harness). There were no tracebacks. Cost: 0.70 GPU-h.

| | sd 51 | sd 52 | mean |
|---|---:|---:|---:|
| solves, kv off | 25 | 25 | 25.0 |
| solves, kv on | 23 | 26 | 24.5 |

**Parity:**
- Mean Δ = **−0.5**, within ±4.
- The greedy root candidate is identical on **364 / 384 = 94.8%** of theorem-runs (≥ 90%).
- **Parity passes.**

**Speed: no gain on the GPU at 5M under the shared-GPU protocol.**
- Search time per theorem was 97.8 s (off) vs 98.8 s (on); Lean time is about 4 s in both.
- With 40 processes sharing the card, the 5M decoder is bound by kernel-launch and time-slicing, not by compute.
  Caching removes FLOPs, not launches.
- The CPU speedup (25–39×) does not transfer at this size.
- A gain is plausible only for larger models (42M), where per-token compute dominates; that remains untested.

**Consequences:**
- `kv` is **permitted** for new experiments in which every arm uses it.
- It is **not credited** with any saving in cost estimates until it is measured at the relevant model size.
- Cheaper GPU search at 5M would need batching across theorems or CUDA graphs, not caching.
