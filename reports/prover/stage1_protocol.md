# LVR-Prover v1, stage 1 protocol: synthetic Lean theorems with exact demonstrations (AC monoid)

Frozen 2026-12-14 21:00 CET, before the runs. This establishes the architecture and proof-search pipeline.
It is not a research phase; see `reports/plan_prover_v1.md` (owner-forwarded reviews, 14 Dec).
- Domain: `lvr/prover_ac.py`. The Python simulator matches Lean on 384/384 moves and 54/54 optimal paths.
- Runner: `scripts/train_prover_ac.py`.
- Grid: `configs/prover_stage1.jsonl`.

## Setup

Goals are `example (M : Type) [CommMonoid M] (x0 … : M) : lhs = rhs` over n distinct atoms. An action is
(lhs node, `mul_comm` / `mul_assoc` / `← mul_assoc`) as a `conv_lhs => rw [...]` tactic with explicit
arguments. This is an **atomic-only** track: no `simp`, `ac_rfl` or other automation. Lean's `ac_rfl`
closes every such goal in one step; it is the automation reference, reported separately.

Training uses imitation with a set-valued loss over all BFS-optimal actions: n ∈ U{4..6}, d ∈ U{1..6},
30k steps, batch 256, AdamW 1e-3 with cosine schedule.

## Arms (3 seeds each: 17, 18, 19)

| arm | encoder | params | block applications per decision |
|---|---|---|---|
| TXT | conventional global-attention transformer over goal text, RoPE (neural baseline) | 1.95M | 4 |
| GR | local (≤ 2-hop, relation-typed) graph attention over both trees + 4 global tokens | 1.95M | 4 |
| GRloop | GR with encoder + 2-block shared core × 6 + decoder (recurrence ablation) | 1.95M | 14 |
| GR14 | GR with 14 untied blocks (compute-matched to GRloop) | 6.8M | 14 |
| R0 | untrained GR (uniform-ish prior): **non-neural search baseline** with the same beam | — | — |

The pilot (seed 1, 6000 steps, dev-only) showed GRloop > GR > GRfull ≈ TXT, with all arms undertrained. GRfull
(global relation biases) is dropped as the locality ablation. In the pilot it was worse than GR at every
cell: n6 d4 greedy `opt` 2 vs 16, beam 10 vs 62.

## Evaluation (500 test goals per cell; seed 20261218; the pilot used a separate generator)

- Tier 1, synthetic generalisation: n = 6 with d ∈ {2, 4, 6, 8, 10}, and n ∈ {7, 8, 10} at d ∈ {4, 6}
  (n = 10 at d = 4 only).
- Metrics: `act`, greedy `opt` (exactly d steps), `solve` (≤ 2d + 4), and `beam4_opt`.
- Lean re-verification: up to 100 claimed greedy solves per cell are replayed in the Lean REPL (`lean_ok`).
- Costs: params, block applications, train time, ms per item.

## Questions (descriptive, with seed ranges; no pass/fail thresholds, since this is the pipeline stage)

1. Does the local + global encoder (GR) beat the global text baseline (TXT) at equal parameters?
2. Recurrence ablation: does GRloop beat GR, and is that explained by compute (GR14)?
3. How much does beam search add over greedy decoding, and over the untrained prior (R0)?
4. Does generalisation to larger terms (n = 7, 8, 10) hold, as in D2c?

The winner (accuracy per compute, with GR as default per the review) initialises stage 2 (verified expert
iteration with a curriculum).

## Diagnostic (added 23:44, outside the frozen grid)

GR seed 17 failed: its test greedy solve is ≤ 3% in every cell after 30k steps, while seed 18 reaches 95% at n6 d6.
The failure may be optimisation instability, since there is no LR warmup at lr 1e-3. Diagnostic runs, reported
separately and not replacing any grid result (`configs/prover_diag_warmup.jsonl`, `scripts/train_prover_ac2.py`):
- GR seed 17 with a 1k-step linear warmup;
- GR seed 20 with and without warmup.

Diagnostic result (dev, 30k steps; test numbers and the report to follow), greedy `solve` at n6 d4 / n6 d8 / n8 d6 /
n10 d4:

| run | n6 d4 | n6 d8 | n8 d6 | n10 d4 |
|---|---|---|---|---|
| GR s20, no warmup | 5 | 0 | 0 | 0 |
| GR s20, warmup | 98 | 90 | 14 | 13 |
| GR s17, warmup | 48 | 14 | 5 | 5 |
| (grid) GR s17, no warmup | 4 | 0 | 0 | 1 |

Warmup rescued the failing seed in 2 of 2 cases: fully for s20, partly for s17. Decision: from here on, every
new run uses a 1k-step linear warmup. The frozen stage-1 and stage-2 grids are not rerun. Their seed failures are
reported as observed, with this diagnostic alongside.
