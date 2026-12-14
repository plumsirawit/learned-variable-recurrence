# Preregistration v2-C2: how much trace supervision does the local rewrite loop need? (FROZEN 2026-12-14 09:19 CET)

Direction approved by the owner on 14 Dec ("C1 then C2"). v2-C showed that the trace-supervised local rewrite
loop (LR) extrapolates exactly on C-ADD and on C-EXPR mod 23. Every exact arm was trace-supervised with an
effectively unlimited number of traced instances: 6000 or 12000 steps × 128 transitions, each from a fresh
instance. C2 asks how few traced instances suffice. It also asks whether verifier-filtered self-training on
answer-only instances can replace the missing traces.

## Arms

All arms use the LR model and step of v2-C: local ±1 band, compaction tape, fixed-point halting, no random
strings (randstr = 0, i.e. LR-tree). Steps and batch are those of v2-C (C-ADD 6000, C-EXPR 12000; batch 128).
Runner: `scripts/train_v2c.py` with the C2 options. With those options unset, the runner behaves exactly as
in v2-C.

- **T-k (trace-only):** every training transition comes from a fixed pool of k traced instances. The pool is
  drawn once per seed from a separate RNG, from the v2-C training distribution (C-ADD n ≤ 8, chain-balanced;
  C-EXPR d ≤ 3).
- **T-k+ST (trace + verified self-training):** as T-k, plus self-training on answer-only instances.
  - Every 20 steps, the model rolls out greedily on 256 fresh training-distribution instances; only their
    final answers are known.
  - If a rollout halts on the correct answer, all its own (state, predicted rewrite) pairs enter a FIFO
    buffer of 20000 pairs.
  - Once the buffer holds ≥ 256 pairs, half of each batch comes from it (st = 0.5).
  - Supervision used: k traces, plus about 77k (C-ADD) or 154k (C-EXPR) answer labels.
  - This is expert iteration / STaR with an exact verifier on the final answer only. Intermediate states are
    never checked against a reference during training.

Grid (3 seeds, 17–19):

| task | k |
|---|---|
| C-ADD | 16, 128, 1024 |
| C-EXPR mod 23 | 128, 1024, 8192 |

T-k and T-k+ST at each k gives 2 tasks × 3 k × 2 arms × 3 seeds = **36 runs**. The k values were set from
1000-step pilots (seed 1, below) to bracket the transition from failure to success.

References from v2-C, not re-run:
- LR-tree with unlimited traces: C-ADD 100% everywhere; p23 99.9/99.7/97.4/90.2.
- The answer-only U stack: 768k (C-ADD) or 1.5M (C-EXPR) answer labels.

## Test

The frozen v2-C test sets are used, generated from the same seeds: 1000 items per size, C-ADD
n = 8/12/16/20 and C-EXPR d = 3/4/6/8. Each is evaluated once, at the end.

Metrics are those of v2-C: final EM, halting EM, traj, step; plus struct and redex on C-EXPR. Also logged:
- answers seen and verified rollouts;
- total wall-clock time (which includes the self-training rollouts).

## Hypotheses (seed means; "2× size" = C-ADD n = 16, C-EXPR d = 6)

- **H4a (self-training helps at intermediate trace budgets).** On C-ADD at k = 128, T-k+ST − T-k ≥ 10 points
  of EM at n = 16.
- **H4b (self-training does no harm when traces suffice).** At the largest k of each task, T-k+ST ≥ T-k − 2
  points at 2× size.
- **H4c (trace efficiency).** Define k\* as the smallest k in the grid with EM ≥ 95% at 2× size in ≥ 2/3
  seeds (∞ if none). Prediction: k\*(T-k+ST) ≤ k\*(T-k) on both tasks.
- **H4d (exploratory; coverage of facts vs procedure).** On C-EXPR, self-training improves structural
  rewrite accuracy more than per-redex arithmetic accuracy. A verifier on final answers cannot supply
  operation-table entries the model never computes correctly. Read from struct and redex at d = 3 and 6.

None is assumed to hold; failures are reported with the same prominence.

## Framing and limits

- Self-training uses a ground-truth final answer per instance (outcome supervision), so it is not
  unsupervised.
- Compaction, halting and tokenisation remain hand-coded, as in v2-C.
- A cold start (k = 0) is not tested. A random step network's chance of producing even the shortest correct
  rewrite exactly is about 1e-7 per instance, so k = 0 would fail trivially without a different exploration
  scheme.
- On resume from a checkpoint, the self-training buffer starts empty (it is not saved). This is logged if it
  occurs.

## Pilot log (1000 steps, seed 1, dev 256 items; pipeline and calibration only, not evidence)

C-ADD (n = 8/12/16/20):

| pilot | result |
|---|---|
| T-16 | 0/0/0/0 |
| T-16+ST | 8/4/2/0 |
| T-16+ST, sampling temperature 1 | 5/2/2/0 |
| T-128 | 59/52/37/35 |
| T-128+ST | 86/82/79/78 |
| T-1024 | 99/100/100/99 |
| T-1024+ST | 100/100/100/100 |

C-EXPR p23 (d = 3/4/6/8):

| pilot | result |
|---|---|
| T-128 | 7/4/4/2 |
| T-128+ST | 5/4/5/4 |

Greedy rollouts were kept (temperature 0).

## Amendments

- 2026-12-14 13:05: header time corrected from 10:00 to 09:19, the actual commit time of the freeze (e0f94ff); no content change.
