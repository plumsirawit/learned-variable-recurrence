# Open-weight calibration pilot: result (descriptive calibration only)

2026-12-29 15:52 CET · Science (swart), from Prover-Euler check-in 26 (`297a77df`, branch `prover-euler`). Analysis plan: `openweight_pilot_prereg.md`, frozen before the pilot. There is no hypothesis test, and nothing here changes a Programme C conclusion. A public 7B prover may have seen benchmark-like data.

**Setup:** BFS-Prover-V2-7B in bf16, on one RTX 4090 (the Pro 6000 job never started). miniF2F Valid (244) at search seed 41, with the frozen Zahedi harness and cold `lake env lean` verification. Settings are as approved: no prompt was truncated, the maximum generation was 127 tokens, and the token limit was hit 0 times.

| expansions | verified | % of 244 | Wilson 95% |
|---:|---:|---:|---|
| 1 | 97 | 39.8 | 33.8–46.0 |
| 2 | 102 | 41.8 | 35.8–48.1 |
| 4 | 112 | 45.9 | 39.8–52.2 |
| 8 | **126** | **51.6** | 45.4–57.8 |

- **Search outcomes:** 129 solved in search; 3 cold-verification failures (self-reference proofs that the cold check correctly rejects); 53 tactic timeouts; 0 infrastructure errors. There were 1,128 policy calls.
- **Cost:** about 0.19 GPU-h (wall time 661 s), i.e. about 1,280 searches per GPU-hour at about 182 tokens/s. CPU-h has not been reported.
- **Comparison, set beside it but not tested:** the 12 Programme C seed-41 Valid cells score 33–46 verified at @8 (13.5–18.9%), and the best C1 parent on Euler scores 46. The 7B model solves 2.7× the best 42M cell.
- **Still to report** (asked of Prover-Euler; counts only):
  - the overlap of the 7B model's solves with the union of the 12 cells;
  - the number of problems only the 7B model solves;
  - CPU-h.
