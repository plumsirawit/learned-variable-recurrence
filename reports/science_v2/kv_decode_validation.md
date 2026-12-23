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
