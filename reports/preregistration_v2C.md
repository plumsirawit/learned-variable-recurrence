# Preregistration v2-C (FROZEN 2026-12-14)

Status: frozen 2026-12-14 00:55 CET by the commit titled "v2-C preregistration frozen", with the owner's
approval, before the first core run. Pilots that only check pipelines (≤ 500 steps, dev only) may run before the
freeze and are labelled `pilot`.

## Motivation (from v2-B, reports/v2B_synthesis.md)

A ~2M-parameter step that is (a) discrete at its interface, (b) local, with a fixed compaction tape, and
(c) trained on its local-context domain, iterated to a fixed point, was exact and self-halting on T3 at
5× the trained iteration count. Global-attention steps with the same data failed beyond 2×. v2-C tests
whether this transfers to **harder, more math-like rewrite procedures**, and how it compares at matched
parameters with standard architectures.

## Tasks (new generator `lvr/bench_v2c.py`; body ≤ 71 tokens in the v2 80-slot layout)

- **C-ADD**: a + b in base 10, n-digit operands, self-delimiting pairs `SEP a_i b_i` (least significant first;
  see decision 5).
  - Rewrite: step 1 merges each pair into a cell a_i + b_i; each later step moves every carry one cell left
    (c_i → c_i mod 10 + [c_{i−1} ≥ 10]); the fixed point is the sum. The iteration count is 1 + the
    longest carry chain + 1, so it depends on the input.
  - Train n ≤ 8; test n = 12, 16, 20 (fresh, balanced on carry-chain length; 22 is the layout maximum).
- **C-MUL**: deferred (decision 1).
- **C-EXPR**: T3 generalised to mod p, operators + − × and unary negation (token 15), prefix order,
  depth ≤ 3 train, depth 4, 6, 8 test (trees ≤ 70 tokens). Two cells: **p = 23** and **p = 97**.
  - Rewrite: every redex (`op n m`, `NEG n`) is replaced by its value at once; the fixed point is one number
    after exactly d steps. Generator and self-check: `lvr/bench_v2c.py`.
  - Reported separately: final-value EM, halting EM (stops after exactly d steps) and per-redex value
    accuracy. This separates structural extrapolation from learning the value table (3p² entries).
- **C-NORM**: dropped (decision 1).

Every task has a deterministic reference rewrite `step(state) -> state`, used both for per-step targets and
for a self-check (iterating the reference step to its fixed point equals the answer).

## Arms (≈ 2M parameters each; runner `scripts/train_v2c.py`, arm names in brackets)

| Arm | Description |
|---|---|
| LR [`LR`] | Local rewrite loop (Gate I enc + R): ±1 attention per layer, compaction tape, per-step targets, short instances + random local strings (fraction 0.3); halts at the fixed point |
| LR-tree [`LR`, `randstr` 0] | As LR, short instances only (no random strings) |
| GR [`GR`] | Same as LR with global attention (locality control) |
| U [`U`] | Untied stack E + 2 blocks + D, full attention, one pass, answer only (C-ADD: digit i read at a_i; C-EXPR: value read at the first body token) |
| I-cont [`Icont`] | Continuous loop z ← R(z), full attention, no re-encoding or compaction; per-iteration targets in fixed positions; halts when the read-out stops changing; same data as LR |
| AR [`AR`] | Same untied stack, causal, **answer-only** autoregressive decoding (reversed digits), greedy; C-ADD only (pilot name SP) |
| AR+pos [`ARpos`, `nope` 1] | AR with position coupling (pair-index embedding, random offset in training), no RoPE; C-ADD only |
| AR-trace [`ARtrace`, `nope` 1] | **Trace-supervised scratchpad**: AR+pos that writes (cell a_i + b_i, carry in, digit) for every position i, LSB first; loss on the whole trace; answer = the digit tokens; C-ADD only |

Position coupling is causally aligned: the position that *predicts* a token of pair i (the token before it)
carries index i. The AR arms are C-ADD only: on C-EXPR the answer is one token (AR reduces to U), and a
trace of full rewrite states does not fit the 128-position budget at depth 8 (documented limitation).

**Hand-coded components (not credited to the learned network):** the token layout (self-delimiting pairs;
prefix order), the compaction tape (LR, GR), the fixed-point halting test (LR, GR: state unchanged; I-cont:
read-out unchanged), the iteration cap, and greedy decoding (AR). The learned network supplies only the
per-step token predictions.

## Extrapolation axes (train → test; reference values from `reports/v2C/ref_baseline.json`)

| Task | Problem size | Computational depth (rewrite steps) | Primitive operations |
|---|---|---|---|
| C-ADD | n ≤ 8 → 12, 16, 20 digits (1.5×, 2×, 2.5×) | ≤ 10 → ≤ 22 (max); mean at n = 20: 11.4 | cell updates: ≤ 90 → mean 93 / 155 / 240 at n = 12 / 16 / 20 |
| C-EXPR | depth ≤ 3 → 4, 6, 8 | = depth: 3 → 8 (2.7×) | redexes: mean 4.7 at d = 3 → 23 at d = 8 (≈ 5×) |

"2× trained size" below refers to the problem-size axis; the other two axes are reported alongside.

## Hypotheses (primary; "size" = n digits for C-ADD, depth d for C-EXPR; trained n ≤ 8, d ≤ 3)

- **H3a**: LR test exact match ≥ 95% at 2× trained size (C-ADD n = 16; C-EXPR d = 6, both moduli), in ≥ 2 of 3
  seeds, per task cell.
- **H3b**: LR − GR ≥ 30 points at the largest test size (C-ADD n = 20, EM; C-EXPR d = 8, halting EM, i.e. the
  structural metric), seed means, per task cell.
- **H3c**: LR ≥ AR-trace and LR ≥ AR+pos in EM at n = 20 on C-ADD (seed means). FLOPs and measured
  runtime per item are reported, not tested.
- **H3d** (exploratory): LR vs LR-tree, read against the coverage of local windows.
- **H3e** (exploratory): LR vs I-cont (discrete vs continuous interface with the same data and supervision).

None of these hypotheses is assumed to hold; failures are reported with the same prominence.

## Metrics (all on the frozen test sets, per size)

- **Final-answer EM** (H3a–c).
- **Termination**: halting EM, i.e. the loop stops exactly when the reference does (LR, GR, I-cont).
- **Intermediate-state correctness**: `traj`, every state of the model's own rollout equals the reference
  state at that step (LR, GR, I-cont); `trace`, the whole scratchpad equals the reference trace (AR-trace).
- **One-step correctness from the oracle state**: `step` (LR, GR).
- C-EXPR, on the input state: **structural rewrite accuracy** `struct` (the reduce / delete / copy pattern is
  right, values ignored) and **local arithmetic accuracy** `redex` (per-redex value accuracy).
- Mean step applications per item (`iters`).

## Comparisons and costs

- **Supervision**: LR, LR-tree, GR, I-cont and AR-trace get per-step traces; U, AR and AR+pos get answers only.
  Tables group arms by supervision; cross-group differences are not attributed to architecture alone.
- **Parameters**: every learned parameter is counted (`n_params_total`) and those that receive gradient
  (`n_params_active`; e.g. the unused decoder and class read-out of LR are inactive). Pilot counts: LR / GR /
  I-cont 2.02M total, 1.48M active; U / AR 2.00M; AR+pos / AR-trace 2.01M.
- **Compute**: equal training steps and batch per task (one example = one transition for LR/GR, one trajectory
  for I-cont, one sequence for U/AR). Reported per arm: training wall-clock, analytic inference FLOPs per item
  (block applications × sequence length) and measured inference ms per item (8 CPU threads).
- **Reference implementation** (`scripts/ref_baseline_v2c.py`): the deterministic rewrite in plain Python
  is exact and takes 0.004–0.03 ms per item on one thread, i.e. 100–1000× faster than any learned arm.
  The learned arms are compared with it for cost, not capability: the question is whether a network can
  *learn* the procedure, not whether it is an efficient way to run it.

## Protocol

- v2-B results (`reports/v2B_synthesis.md`) were obtained on dev splits with 1–3 seeds and stay exploratory;
  v2-C uses new generators and fresh test sets fixed at this freeze. v1 and all negative results are kept.
- Seeds 17, 18, 19. Batch 128, AdamW (lr 1e-3, betas 0.9/0.95, wd 0.01), cosine to 10%, grad clip 1.0.
- Steps per task, identical for every arm: **C-ADD 6k, C-EXPR 12k**. Equal steps replace the FLOP matching
  of the draft; FLOPs per item are reported.
- Grid: C-ADD × {LR, LR-tree, GR, U, AR, AR+pos, AR-trace, I-cont} + C-EXPR p = 23 and p = 97 × {LR, LR-tree,
  GR, U, I-cont}, × 3 seeds = **54 runs**. Queue `configs/v2C/core.jsonl`.
- Dev (monitoring only): 256 items per size, seed 4242 + size, every 500 steps.
- Test: generated once at the end of each run from seed 20261214 × 100 + size (identical across runs),
  1000 items per size; C-ADD chain-balanced, C-EXPR exact depth, trees ≤ 70 tokens. Reported once.
- Compute: **CPU only**, 8 threads per job, at most 4 concurrent jobs (32 threads) at nice 15 / ionice 3,
  `CUDA_VISIBLE_DEVICES=""`; back off to 1 job if other users' load exceeds half the machine. No GPU.
- Deviations from this file are logged below the pilot log as dated amendments.

## Decisions resolved at the freeze

1. C-MUL is deferred until C-ADD and C-EXPR are in; C-NORM is dropped.
2. SP gets the same random-string augmentation as LR (random digit-pair strings).
3. Positions: RoPE with 80 slots (128 for SP); C-ADD n ≤ 22 by layout.
4. Chain-balanced sampling for C-ADD in training and test (`gen_add(chain=...)`).
5. Self-delimiting C-ADD layout `SEP a_i b_i` (pilot: interleaving is not locally parseable).
6. Strong baselines AR+pos and AR-trace without RoPE (pilot: with RoPE, AR+pos does not extrapolate).
7. C-EXPR gets 12k steps and reports per-redex value accuracy; cells p = 23 and p = 97.
8. CPU only (the full grid, ~55 job-hours, fits on 32 threads in about 14 h; avoids any GPU contention).

## Scope

- Out of scope for v2-C: scaling laws, Lean integration, open-ended architecture search.
- After v2-C (direction C2, approved): a small controlled experiment on learning the step with weaker
  supervision (trace-free, answer-only curriculum, or distillation from a teacher), on C-ADD first.

## Framing

The claim under test is **compositional generalisation through discrete, local, trace-supervised recurrent
transitions**, not learned variable recurrence in its original unrestricted latent form (v1 and the
continuous arms are the evidence for that distinction). The coverage principle from v2-B ("a learned local
step extrapolates when every local context met at test time was covered in training") is an **empirical
hypothesis** supported by T3, not an established result; H3d tests it further.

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
- 2026-12-14 00:50, C-ADD I-cont (continuous loop, per-iteration targets), 500 steps, dev EM (halting EM) at
  n = 8 / 12 / 16 / 20: 99.6 (82.8) / 31.3 (44.1) / 2.0 (22.7) / 0.8 (8.2); 1.7 s per step on 8 threads.
- 2026-12-14 00:50, before the freeze: an external review (forwarded by the owner) asked for explicit
  extrapolation axes, answer-only vs trace-supervised autoregressive controls (AR renamed from SP; AR-trace
  added; position coupling causally aligned), separated metrics (struct / redex / step / traj / halt / final),
  supervision-, parameter- and compute-matched reporting with a reference-implementation baseline, the
  coverage principle stated as a hypothesis, and the framing above. All were adopted in this file before
  the freeze; runner smoke-tested on every arm × task.

## Amendments

- 2026-12-14 01:40: concurrency raised from 4 to 12 jobs × 8 threads (owner raised the CPU allowance to 96
  cores). Compute per run, seeds and all other commitments are unchanged.
- 2026-12-14 02:13: **speed-up without changing results.** Profiling showed ~100% of time in the network's
  matrix multiplies (PyTorch/MKL; data generation negligible, so a C/C++ port would not help). The runner now
  drops the all-PAD columns between the longest body in a batch and the query slots, keeping every
  remaining token's original RoPE position (`Block.pos_ids`). PAD keys are masked and PAD outputs unused, so
  this is exact: losses agree with the untrimmed path to 6 decimals for LR, GR and U (I-cont: 1e-6). Speed-up
  2.3× (C-ADD) to 3.5× (C-EXPR) per step. Checkpoint/resume added (every eval; verified exact). The runs in
  progress were restarted from scratch with the new code; the three finished runs (C-ADD LR, LR-tree, GR, seed 17)
  are kept. The queue was reordered longest-first. Nothing else changed.
- 2026-12-14 09:05 (post-completion, exploratory): `configs/v2C/x97long.jsonl`, p97 LR and LR-tree at 48k steps (4× budget), seeds 17 and 18, to separate budget from capacity on the mod-97 table. Not part of any preregistered verdict.
