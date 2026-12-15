# LVR-Prover v1, stage 1b protocol: warmup baseline and ~5M scale (AC monoid, atomic track)

Frozen 2026-12-15 04:01 CET, before the runs. Grid: `configs/prover_stage1b.jsonl`; runner: `scripts/train_prover_ac2.py`.

## Why

- Stage 1 (frozen 21:00, still finishing) showed that the GR family fails on some seeds because it sits on a long
  plateau. A 1k-step LR warmup rescued 2 of 2 failing seeds in a diagnostic.
- Stage 1b gives the interpretable baseline the owner asked for (14 Dec): a fixed recipe with 3 seeds.
- It also takes the first step to the week target of ~5M parameters.
- The recurrent and 14-block variants are not rerun here. Their stage-1 results stand.

## Arms (seeds 17, 18, 19; all with warmup 1000; 30k steps; bs 256; lr 1e-3 cosine; training range n 4..6, d ≤ 6)

| arm | encoder | d / heads / ffn | params |
|---|---|---|---|
| TXT-2M-w | global text transformer (neural baseline) | 192 / 6 / 880 | 1.96M |
| GR-2M-w | local + global graph | 192 / 6 / 880 | 1.95M |
| TXT-5M-w | global text transformer, parameter-matched | 320 / 8 / 1280 | 4.94M |
| GR-5M-w | local + global graph | 320 / 8 / 1280 | 4.94M |

## Evaluation

As in stage 1:
- test cells (500 goals each);
- greedy decoding and beam 4;
- budget-matched neural best-first search (16–1024 expansions) against BFS and the heuristic GBF baseline;
- REPL replay of greedy proofs;
- independent `lake env lean` re-verification of all best-first proofs.

## Questions (descriptive, per seed)

1. With warmup, are all 3 GR-2M-w seeds successful (n6 d6 greedy solve ≥ 80%)?
2. Size generalisation: GR vs TXT at n ∈ {7, 8, 10}, at both sizes.
3. Does 5M help either encoder, in distribution or out of distribution? D2c precedent: no gain at 5M.

## Diagnostic (added 15 Dec 05:46, outside the grid)

At the shared lr 1e-3, both 4.94M models learn much more slowly than the 2M ones:
- TXT-5M-w finished at n6 d4 dev solve 66% (s17) and 7% (s18), against 100% for TXT-2M-w;
- GR-5M-w is at 1% after 15k steps.

This may be an LR confound rather than a property of scale. Diagnostic: both 5M encoders, seed 17, lr 3e-4
(`configs/prover_diag_lr5m.jsonl`). It is reported alongside the frozen grid and does not replace it.
