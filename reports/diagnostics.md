# Diagnostics log (Phase 1, protocol v1 failure analysis)

All toy runs are CPU-only, single-task, on separate generated samples (not dev/test): U architecture,
AdamW lr 1e-3, batch 64. Scripts: `scripts/diag_toy_t1.py`, `scripts/diag_toy_lookup.py`.

| Toy (T1 inputs, h=1) | Target | Steps | Result |
|---|---|---|---|
| copy_start | start vertex (fixed position 66) | 800 | 100% by 600 steps |
| succ_of_0 | successor of vertex 0 (fixed position 2) | 800 | 100% by 400 steps |
| succ_of_start, sinusoidal | real T1 h=1 label | 8,000 | chance (loss ≈ ln 32) |
| succ_of_start, sinusoidal + √d embedding scale | real T1 h=1 label | 1,500 | chance |
| succ_of_start, RoPE | real T1 h=1 label | 4,000 | chance |

Interpretation (provisional): the plumbing is fine (fixed-position reads are learned fast). The
content-addressed lookup, i.e. "find the start vertex's row, read the next position" (an
induction-head-like circuit), sits on a long optimisation plateau: at initialisation, attention
averages over positions and the label carries almost no gradient signal. The P0 v1 budget
(6,000 updates for U) is far inside that plateau for every task. GPU pilots (10×B, LR 3e-4 vs 1e-3)
are queued; meanwhile a 20,000-step CPU RoPE toy is running.

The RoPE option is implemented as model config `pos: "rope"`. The default `"sin"` keeps v1 configs
bit-identical. It becomes a protocol change only if adopted uniformly in a v2 amendment.
