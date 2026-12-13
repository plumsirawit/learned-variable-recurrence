# Preregistration v2-C: DRAFT (not frozen)

Status: draft 2026-12-13 19:10 CET. This file will be frozen by a commit titled "v2-C preregistration frozen"
before the first core run. Pilots that only check pipelines (≤ 500 steps, dev only) may run before the
freeze and are labelled `pilot`.

## Motivation (from v2-B, reports/v2B_synthesis.md)

A ~2M-parameter step that is (a) discrete at its interface, (b) local, with a fixed compaction tape, and
(c) trained on its local-context domain, iterated to a fixed point, was exact and self-halting on T3 at
5× the trained iteration count. Global-attention steps with the same data failed beyond 2×. v2-C tests
whether this transfers to **harder, more math-like rewrite procedures**, and how it compares at matched
parameters with standard architectures.

## Tasks (new generator `lvr/bench_v2c.py`; longer layout, body up to 192 tokens)

- **C-ADD**: a + b in base 10, n-digit operands, self-delimiting pairs `SEP a_i b_i` (least significant first;
  see decision 5).
  - Rewrite: step 1 merges each pair into a cell a_i + b_i; each later step moves every carry one cell left
    (c_i → c_i mod 10 + [c_{i−1} ≥ 10]); the fixed point is the sum. The iteration count is 1 + the
    longest carry chain + 1, so it depends on the input.
  - Train n ≤ 8; test n = 12, 16, 20 (fresh, balanced on carry-chain length; 22 is the layout maximum).
- **C-MUL**: n-digit × 1-digit, then n × 2-digit via partial products plus C-ADD style carry rewriting.
  Train n ≤ 6; test n = 9, 12.
- **C-EXPR**: T3 generalised to mod p, operators + − × and unary negation (token 15), prefix order,
  depth ≤ 3 train, depth 4, 6, 8 test (trees ≤ 70 tokens). Two cells: **p = 23** and **p = 97**.
  - Rewrite: every redex (`op n m`, `NEG n`) is replaced by its value at once; the fixed point is one number
    after exactly d steps. Generator and self-check: `lvr/bench_v2c.py`.
  - Reported separately: final-value EM, halting EM (stops after exactly d steps) and per-redex value
    accuracy. This separates structural extrapolation from learning the value table (3p² entries).
- *(Optional, if time allows)* **C-NORM**: boolean formula to negation normal form by local
  De Morgan / double-negation rewrites. Train depth ≤ 3, test ≤ 8.

Every task has a deterministic reference rewrite `step(state) -> state`, used both for per-step targets and
for a self-check (iterating the reference step to its fixed point equals the answer).

## Arms (≈ 2M parameters each)

| Arm | Description |
|---|---|
| LR | Local rewrite loop: ±1 attention per layer, compaction tape, per-step targets, trained on short instances + random local strings (full step domain); halting at the fixed point |
| LR-tree | As LR, but trained on short instances only (no random strings) |
| GR | Global-attention rewrite loop, same data as LR (locality control) |
| U | Untied stack (E + 2 blocks + D), answer only |
| I-cont | Continuous looped Gate I with per-iteration trace supervision (v2-A best arm) |
| SP | Decoder-only Transformer with a scratchpad (autoregressive rewrite trace), same params, greedy decoding |

## Hypotheses (primary)

- **H3a**: LR exact match ≥ 95% at 2× trained size on C-ADD and C-EXPR, in ≥ 2/3 seeds.
- **H3b**: LR − GR ≥ 30 points EM at 4× trained size, on every task.
- **H3c**: LR ≥ SP at 4× trained size, with fewer FLOPs per solved item (FLOPs measured analytically).
- **H3d** (exploratory): LR-tree vs LR. The gap is predicted by the fraction of test windows not covered by
  short-instance training (coverage count, as for T3 in v2-B).

## Protocol

- Seeds 17, 18, 19. Steps fixed per arm (6k for LR/GR/I-cont; SP and U matched in FLOPs to LR).
- Dev for monitoring; fresh test sets generated once from a seed fixed at the freeze; reported once.
- Resources from 14 Dec: GPU under the reservation, ≤ 75% by default, a per-job VRAM cap, and never
  displacing other users. CPU jobs set `CUDA_VISIBLE_DEVICES=""`.

## Open decisions before freeze

1. C-MUL partial-product layout (keep the step local?).
2. Whether SP gets the same random-string augmentation (fairness: yes).
3. Exact body length / positional scheme (RoPE, positions ≤ 256).
4. C-ADD carry chains: with uniform digits at n = 8, the reference uses 2–3 iterations in 96% of cases
   (histogram of trajectory lengths 1..5: 52 / 3480 / 1324 / 126 / 18 of 5000). Train and test therefore need
   **chain-balanced sampling** (the `chain` argument of `gen_add`), or the depth OOD is trivial.
   Generator and reference rewrite: `lvr/bench_v2c.py` (self-check passes on n ≤ 32).
5. **C-ADD layout (decided in pilot):** self-delimiting pairs `SEP a_i b_i`, so operands fit n ≤ 22 in the
   71-slot body (tests n = 12, 16, 20). Plain interleaving failed for the local step: a token's role
   (a or b digit) is a position-parity property that no bounded window can see. This is a design rule
   for local rewriting: **the input encoding must be locally parseable**.

6. **SP strength.** The plain reversed-digit SP does not learn C-ADD in 500 steps (pilot). Proposal: two SP
   variants, SP (plain) and SP+pos (position coupling: pair i's tokens and answer digit i share a learned
   index embedding, random offset in training; no RoPE, as in the literature). SP+pos is the fair
   "strong baseline". Pilot: with RoPE kept, SP+pos does not extrapolate at all; without RoPE it does a
   little at 500 steps (below).
9. **Compute.** v2-C models are ~2M parameters at sequence length ≤ 86; one 6k-step run takes ~30 min on
   8 CPU threads. The full grid (~60 runs) is ~4–8 h on 64 CPU threads, so **v2-C runs on CPU** and needs
   no GPU (the GPU is in use by another user, 39 GB, at 00:10 on 14 Dec). This removes any risk of GPU
   memory interference.
7. **C-EXPR budget.** Values are the bottleneck (per-redex accuracy 35% after 500 steps at p = 23). Proposal:
   C-EXPR arms get 12k steps (twice C-ADD), with the per-redex accuracy curve reported, so a failure of
   values is not confused with a failure of extrapolation.
8. **C-MUL** is deferred until C-ADD and C-EXPR core runs are in (scope control). C-NORM is dropped.

## Pilot log (pipeline checks, ≤ 500 steps, seed 1, not evidence for H3)

- 2026-12-13 19:55, `scripts/train_v2c.py`, C-ADD, n ≤ 8 trained, randstr 0.3, 256 chain-balanced items per n.
  - Interleaved layout: LR (local) does not learn (loss 0.14, n8 11%); GR n8 100%, n12 0%.
  - Self-delimiting layout, 500 steps, EM (iteration count exactly as in the reference):

    | Arm | n = 8 | n = 12 | n = 16 | n = 20 |
    |---|---|---|---|---|
    | LR | 100 (100) | 100 (100) | 100 (100) | 100 (100) |
    | GR | 99.6 | 88.3 | 4.7 | 4.3 |
    | U (answer-only, 1 pass) | 92.2 | 40.2 | 9.4 | 1.2 |

  - 21:10: U = untied E + 2 blocks + D, full attention, sum digit i read at token a_i, no rewrite supervision.
    Still under-fit in distribution at 500 steps (92%), so this row only checks the pipeline; core runs
    match U to LR in FLOPs. Length extrapolation already looks like GR's (falls off past 12 digits).
    | SP (autoregressive, reversed digits) | 10.9 | 0 | 0 | 0 |

  - 22:15: SP = same untied stack, causal, `[PM] body SEP s_0..s_n`, loss on the answer, greedy decoding.
    Not learning in 500 steps (loss 1.16). The output digit i must find pair i at a distance that depends
    on n and i, an index lookup that is known to be slow. A full rewrite-trace scratchpad does not fit
    (n × iterations tokens), so SP uses the digit-aligned reversed format. Open decision: SP training
    budget and whether to add index hints (position coupling) as a stronger SP variant.
- 2026-12-13 22:15, C-EXPR (mod 97, + − ×, unary NEG; train depth ≤ 3; random strings 0.3), 500 steps:

    | Arm | depth 3 | 4 | 6 | 8 |
    |---|---|---|---|---|
    | LR value EM | 3.1 | 1.2 | 2.0 | 0.4 |
    | LR iterations = depth | 100 | 100 | 100 | 100 |
    | GR value EM | 2.3 | 1.2 | 2.3 | 0 |
    | GR iterations = depth | 100 | 97.7 | 61.7 | 33.6 |

  - The **structure** of the rewrite (which tokens reduce, when to halt) is learned in 500 steps and the
    local arm extrapolates it exactly to depth 8. The **values** are not learned: the step must memorise
    three 97 × 97 tables (28k entries). C-EXPR therefore separates two factors: structural
    extrapolation (locality) and the value function (sample complexity). Proposed for the freeze:
    report both, plus per-redex value accuracy, and give the value table its training budget (or a
    smaller modulus, e.g. 23, as a second cell).
- 2026-12-13 23:05, C-EXPR p = 23, 500 steps (value EM / halts after d / per-redex value accuracy):

    | Arm | depth 3 | 4 | 6 | 8 |
    |---|---|---|---|---|
    | LR | 8.2 / 100 / 34.8 | 9.4 / 99.2 / 36.7 | 7.0 / 98.4 / 36.8 | 7.4 / 97.7 / 37.3 |
    | GR | 7.0 / 100 / 33.0 | 7.4 / 100 / 30.5 | 4.3 / 74.2 / 29.8 | 3.5 / 52.7 / 29.8 |

  - Same split as p = 97: the halting structure extrapolates for LR and not for GR; the value table is still
    being learned. LR's per-redex accuracy does not drop with depth (34.8 → 37.3), which is consistent
    with a value function that is depth-independent.
- 2026-12-14 00:15, C-ADD SP+pos (position coupling), 500 steps, EM at n = 8 / 12 / 16 / 20:
  - with RoPE: 63.7 / 0.4 / 0 / 0 (loss 0.15);
  - without RoPE (`nope`): 50.0 / 5.5 / 12.5 / 3.9 (loss 0.19). Under-fit; extrapolation signal only
    without RoPE, so the strong baseline is SP+pos without RoPE.
