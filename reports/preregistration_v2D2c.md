# v2-D2c preregistration: generalisation of goal-conditioned rewriting to larger objects

Frozen 2026-12-14 19:31 CET, before any core run. Task and environment as in D2a/D2b (B⁺₄,
`lvr/bench_v2d2.py`). Runner: `scripts/train_v2d2c.py`. Grid: `configs/v2D/d2c.jsonl`. GPU queue:
`scripts/run_queue_gpu.py`. Roadmap: `reports/roadmap_D2c_prover.md`, the one focused block before
LVR-Prover v1.

## Changes from D2a

- **Representation:** one token per position carrying the aligned pair (u_i, t_i).
- **Loss:** set-valued, −log Σ over all optimal actions. HALT is optimal iff u = t.
- **Head:** policy only (structured action: pointer over (position, axiom) + HALT from a mean-pooled
  summary).

## Arms (4 distinct blocks, d 192, 6 heads, FFN 880, ≈ 1.95M params unless stated)

| arm | communication | block applications per decision |
|---|---|---|
| Grope | global attention, RoPE | 4 |
| Grb | global attention, clipped relative bias (±8) | 4 |
| L4 | band \|i − j\| ≤ 4, relative bias | 4 |
| L4g4 | band ≤ 4 + 4 global tokens (local plus global communication) | 4 |
| MPn | message passing: band ≤ 1; encoder, shared 2-block core × r, decoder; r = n (rounds scale with object size) | 2 + 2n |
| MP12 | the same, r = 12 fixed | 26 |
| L4g4-5M, Grope-5M | d 320, FFN 1280 (≈ 4.9M params) | 4 |
| R0 | untrained Grope (steps = 0): reference prior for search | 4 |

Seeds 17, 18, 19. That is 8 trained arms × 3 seeds = 24 runs, plus R0 × 3 seeds, for 27 runs. Each
trained run takes 6000 steps at batch 256, with AdamW 1e-3, a cosine schedule and clip 1.0. Training
data: n ∈ U{8..12}, d ∈ U{0..6}.

## Test (500 pairs per cell, seed 20261217; cached at /tmp/lvr-spongn/v2d_cache)

- Proof depth at n = 12: d ∈ {4, 6, 10, 16}.
- Object size: (16, 6) and n ∈ {24, 32, 48} at d ∈ {4, 6}, i.e. up to 4× the largest training size.

Metrics:
- `opt`: greedy rollout halts at t in exactly d steps.
- `solve`: within 2d + 4 steps.
- `act`: the first decision is optimal.
- `beam4_opt`: beam of width 4 over summed log-probabilities, expanding legal moves only; success if t is
  reached within d steps.

MPn is also evaluated at a fixed r = 12. The search prior is checked against R0.

## Hypotheses (seed means of `opt` unless stated)

- **H8a (local communication generalises to larger objects).** L4g4 − Grope ≥ 20 points at n48 d6, and
  L4g4 ≥ 95 there.
- **H8b (global tokens help on long proofs).** L4g4 − L4 ≥ 5 points, averaged over n12 d ∈ {10, 16}.
- **H8c (rounds scaling with size).** MPn (r = n) ≥ MP12 − 2 at n48 d6. This is the "input-dependent
  computation" hypothesis for message passing.
- **H8d (message passing vs a stack at matched parameters).** MP12 ≥ L4 − 3, averaged over all 11 cells.
- **H8e (scale to ≈ 5M).** L4g4-5M − L4g4 ≥ 3 at n12 d16, and L4g4-5M ≥ 95 at n48 d6.
- **H8f (exploratory; search).** Beam 4 over each trained arm vs greedy, and vs the R0 prior, at n12 d16
  and n48 d6. Descriptive only.

None is assumed to hold.

## Pilot log (seed 1, 6000 steps, dev-only pilot generator, 200 pairs per cell; not evidence)

`opt` greedy (%), with beam 4 in brackets:

| arm | n12 d10 | n12 d16 | n24 d6 | n32 d6 | n48 d6 |
|---|---|---|---|---|---|
| R0 (untrained) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) |
| Grope | 92 (98) | 45 (68) | 70 (94) | 62 (90) | 40 (77) |
| Grb | 82 (92) | 27 (50) | 96 (100) | 89 (98) | 66 (92) |
| L4 | 86 (97) | 35 (64) | 100 (100) | 100 (100) | 100 (100) |
| L4g4 | 94 (100) | 54 (70) | 100 (100) | 100 (100) | 99 (100) |
| MPn (r = n) | 90 (97) | 50 (68) | 100 (100) | 98 (100) | 0 (100) |
| MPn at r = 12 | 90 (97) | 50 (68) | 100 (100) | 99 (100) | 100 (100) |
| MP12 | 88 (96) | 42 (64) | 100 (100) | 100 (100) | 100 (100) |

The pilot already suggests the following. H8a holds. H8c fails strongly: with 48 rounds, greedy decoding
collapses to 0% while beam still finds proofs, the same pattern as D1/D2a where extra iterations hurt.
H8d holds. These hypotheses are preregistered as stated anyway, so the confirmatory runs with new seeds
and the test generator decide.

## Amendments

- 19:54 (bug fix, no design change). The six ≈ 5M runs (L4g4-5M, Grope-5M) crashed at step 1, because
  d = 320 is not divisible by 6 heads. They are rerun with 8 heads (head dim 40) and otherwise unchanged
  (configs/v2D/d2c_5m_rerun.jsonl). The 21 runs at ≈ 2M were complete and their test numbers seen before
  the rerun. The 5M hypothesis (H8e) and its thresholds are unchanged.
