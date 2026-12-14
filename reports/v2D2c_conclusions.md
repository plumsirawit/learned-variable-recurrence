# v2-D2c conclusions: generalisation of goal-conditioned rewriting to larger objects

Completed 2026-12-14 20:00 CET: 27/27 runs on GPU, including the six 5M runs, rerun after a head-count bug
(see the amendment). Tables: `reports/v2D/results_d2c.md`. Preregistration: `reports/preregistration_v2D2c.md`.
Training used n ≤ 12 and d ≤ 6; the test goes to n = 48 (4×) and d = 16.

## Verdicts (seed means of greedy `opt`)

| | criterion | result | verdict |
|---|---|---|---|
| H8a | L4g4 − Grope ≥ 20 and L4g4 ≥ 95 at n48 d6 | 99.8 vs 40.5 | **PASS** |
| H8b | L4g4 − L4 ≥ 5 on n12 d10/16 | 66.6 vs 60.8 | **PASS** (+5.8) |
| H8c | MPn (rounds = n) ≥ MP12 − 2 at n48 d6 | 65.7 vs 99.0 | **FAIL** (the same weights at r = 12: 99.7) |
| H8d | MP12 ≥ L4 − 3, all cells | 92.8 vs 92.8 | **PASS** (equal, at 6.5× the compute) |
| H8e | L4g4-5M − L4g4 ≥ 3 at n12 d16, and ≥ 95 at n48 d6 | 44.3 vs 45.4; 99.7 | **FAIL** (no gain from scale) |

## Findings

1. **Size generalisation comes from local communication, essentially for free.** Every arm restricted to
   a local band (L4, L4g4, MP12) is ≥ 99% optimal at n = 48 after training on n ≤ 12, in all seeds.
   Global attention degrades with size: RoPE falls to 40.5, and the relative bias to 34.6 with seeds at
   0–55. With aligned pair tokens and the set-valued loss, the global arms are better than in D2a (n24 d6:
   73 vs D2a's 38.6 at n20 d6), but they still fail.
2. **Scaling up the global model makes size generalisation worse.** Grope-5M reaches only 14.9 at n48 d6,
   against 40.5 at 2M. Capacity is spent on position-specific solutions. L4g4-5M stays at 99.7.
3. **Depth is a different problem, and global context helps it.** On 16-step proofs at n = 12, the
   global RoPE model is best (55.7). Then come L4g4 at 45.4, MP at about 41 and L4 at 38.9. Global tokens
   recover part of the gap (H8b). No arm and no size reaches 60% greedy. Doubling the parameters does
   nothing (H8e). Beam 4 adds 15–25 points at d16 for every arm. The search prior matters: the untrained
   reference gets 0.3% with the same beam.
4. **Recurrence (message passing) helps neither size nor depth.** MP12, with shared rounds, equals the
   4-block local stack (H8d) at 6.5× the block applications. Scaling the rounds with object size (r = n)
   breaks greedy decoding at n = 48 (65.7, with seeds at 43–90). The same weights at the trained round
   count give 99.7. This is the fourth confirmation (D1, D2a, D2c, and v2-B's drift diagnosis) that running
   a learned recurrence beyond its trained iteration count is harmful unless the state is discrete and
   counter-free.

## Consequences for LVR-Prover v1

- **Encoding:** local structure (a band or graph over the term or goal), plus a few global tokens
  (L4g4-style). This is the only arm that is both size-invariant and competitive on depth. Avoid pure
  global attention with absolute or rotary positions for proof states of variable size, especially when
  scaling the model up.
- **Search:** long proofs need external search. The policy's 2–3% per-step error compounds, and beam
  search recovers a large part of it (`act` at d16 is about 90%; `opt` is 45–56% greedy and 69–73% with
  beam 4).
- **Recurrence:** keep it as an ablation only (fixed rounds), never scaled at test time.
- **Size:** about 2M was enough here, and 5M gave nothing on the synthetic task. The 5M target for the
  prover is justified by richer Lean states, not by this result.

## Costs

| arm | params | block apps per decision | train time (GPU, 7 concurrent jobs) |
|---|---|---|---|
| Grope, Grb, L4, L4g4 | 1.96M | 4 | 213–254 s |
| MP12 | 1.96M | 26 | 657 s |
| MPn | 1.96M | 26 (98 at n = 48) | 663 s |
| 5M arms | 4.9M | 4 | about 300 s |

The BFS reference is exact. At n = 48, d = 6 it needs about 50k states and 0.3 s per instance.

## Limitations

- One task family: the positive braid monoid, length-preserving, with a small alphabet. Size
  generalisation here is a favourable case for locality, because rewrites are local and optimal moves
  are mostly local too.
- Test numbers were read as runs finished, and the 5M arms were rerun after a configuration bug. The
  hypotheses and thresholds did not change (amendment, 19:54).
