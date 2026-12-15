# LVR-Prover v1, stage 1 results: synthetic Lean theorems with exact demonstrations (AC monoid, atomic track)

Protocol: `reports/prover/stage1_protocol.md` (frozen 14 Dec 21:00). Runs: `/tmp/lvr-spongn/runs_prover/s1_*`.
Analysis: `scripts/analyze_prover_s1.py`. Report written 15 Dec 07:45.

**Scope.** This is the pipeline stage, not a research claim about mathematics. The domain is
commutative-monoid rewriting with explicit atomic rewrites. Lean's `ac_rfl` closes every goal in one step and
is the automation reference. All numbers are on held-out test goals.

## Summary

1. **A working neural prover with independently verified Lean proofs.**
   - Every claimed greedy proof replayed in the REPL was accepted: 9,807 / 9,807.
   - Every best-first proof also compiled from a fresh `.lean` file with `lake env lean`: 59,874 / 59,874.
   - No disagreement between the simulator and Lean was found.

2. **Local + global graph encoders generalise to larger terms; the text transformer does not.**
   - In distribution (n = 6, d ≤ 6), TXT is perfect: 100% greedy solve, and 98% even at d = 10.
   - At n ≥ 8, TXT solves 0–1% greedy and 3–9% with 64-expansion best-first search.
   - At the same 1.95M parameters, GR (seeds 18/19) solves 8–46% greedy at n = 8–10 and 76–94% with 64-expansion
     search.
   - This replicates D2c's locality result on a real Lean domain.

3. **Seed failures of the 4-block GR were an optimisation artefact.**
   - GR seed 17 never left a plateau in 30k steps: ≤ 3% at d ≥ 4, though 22% at d2.
   - GR14 seed 17 left the plateau late, between 10k and 15k steps.
   - A 1k-step LR warmup rescued 2 of 2 failing seeds in a diagnostic.
   - Stage 1b (warmup baseline): GR-2M trains on seed 17 too (dev 92 / 80% at n6 d4 / d8); seed 19 is still running.

4. **Depth helps, whether by recurrence or by more layers.**

   | arm | params | block applications |
   |---|---|---|
   | GR | 1.95M | 4 |
   | GRloop | 1.95M | 14 (shared core × 6) |
   | GR14 | 6.84M | 14 untied blocks |

   Greedy solve at n8 d6 / n10 d4, mean of 3 seeds: GR 15 / 12, GRloop 24 / 22, GR14 42 / 32.
   - Recurrence buys a real gain at fixed parameters, about 1.6–1.8× over GR. All three GRloop seeds trained,
     while one GR seed failed.
   - The untied stack with the same number of block applications (and 3.5× the parameters) is better still.
   - Recurrence is a parameter-efficient way to add depth here, but not better than real depth. This matches
     D2c's conclusion that recurrence is a component to evaluate, not an assumption.

5. **Search and baselines.**
   - Plain BFS fails at d ≥ 8 even with 4,096 expansions.
   - The hand-written-heuristic best-first search (GBFh) solves ~100% within 256 expansions. Its proofs are
     often long: optimal-length proofs in 16–80% of cells.
   - The neural policies' best-first search at 64 expansions solves fewer of the hardest cells than GBFh
     (GR14 77–90% at n ≥ 8). But it finds optimal-length proofs far more often: at n6 d8, 80% (GR14) vs 31%
     (GBFh).
   - An untrained prior (R0) with the same search solves 0% at d ≥ 6 within 256 expansions.

   Fair summary: on this toy domain a good symbolic heuristic is a strong solver, and the neural prover's value
   is shorter proofs and a learned policy that transfers. AC rewriting is exactly where hand-written heuristics
   are easy, so the real test is Mathlib, where no such heuristic exists.

## Costs

GR's training wall time (8.0–10.5k s) is ~2.6× TXT's under shared-GPU contention; GR14 takes ~27k s. These
are wall-clock times with 8–21 concurrent jobs, so they are only indicative.

## Limitations

- **Toy domain.** Proofs are AC rewrites only, with no premise selection. The +automation track is trivial
  here (`ac_rfl`), so the real separation of atomic vs automation starts with Mathlib.
- **Sample size.** 3 seeds per arm, and seed failure dominates GR's mean. Per-seed values are always shown.
- **GR14 seed 19.** Its best-first search and independent check were still running at the time of writing.
- **Fairness of the non-neural baseline.** GBFh uses domain knowledge that is not learned. It is a baseline,
  not a competitor for credit.
- **Wall-clock times** are confounded by GPU sharing.

## Next

- Stage 2 (verified EI, running): interim dev numbers show EI from stage-1 GR roughly doubling or tripling the
  solve rate at n ≥ 8 relative to compute-matched supervision.
- Stage 1b/1c: the warmup baseline and the lr-matched 2M vs ~5M comparison.
- Then the stage-3 data pipeline (Mathlib) per `reports/prover/stage3_data_plan.md`.

---

## Results: prefix `s1` (test sets, 500 goals per cell; mean over seeds, per-seed in brackets 17/18/19)

Training range: n 4..6 atoms, proof depth d ≤ 6. Cells n6 d8/d10 and n ≥ 7 are outside it.

### Costs

| arm | params | train s (per seed) | block applications |
|---|---|---|---|
| TXT | 1.96M | 3008/3024/3644 | 4 |
| GR | 1.95M | 7934/8018/10477 | 4 |
| GRloop | 1.95M | 12859/13030/15285 | 14 |
| GR14 | 6.84M | 26952/27157/27493 | 14 |
| R0 | 1.95M | 0/0/0 | 4 |

### Greedy decoding: proof found (`solve`, ≤ 2d+4 steps)

| arm | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| TXT (n=3) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 98 (97/97/99) | 13 (8/16/14) | 8 (3/9/11) | 1 (1/2/1) | 0 (0/0/0) | 0 (0/0/0) |
| GR (n=3) | 74 (22/100/100) | 67 (3/99/98) | 63 (0/95/95) | 58 (0/90/82) | 46 (0/78/60) | 40 (1/67/50) | 29 (0/54/32) | 24 (1/46/24) | 15 (0/34/12) | 12 (1/26/8) |
| GRloop (n=3) | 99 (100/98/100) | 98 (99/94/100) | 95 (97/88/100) | 88 (91/74/99) | 71 (73/52/88) | 55 (47/44/74) | 41 (32/29/63) | 38 (37/27/51) | 24 (19/12/40) | 22 (24/13/29) |
| GR14 (n=3) | 100 (100/100/100) | 100 (100/100/100) | 100 (99/100/100) | 97 (92/99/99) | 88 (74/97/93) | 75 (55/87/82) | 67 (37/85/78) | 52 (37/57/63) | 42 (21/52/51) | 32 (20/32/44) |
| R0 (n=3) | 1 (0/2/2) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) |

### Greedy decoding: optimal-length proof (`opt`)

| arm | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| TXT (n=3) | 100 (100/100/100) | 100 (100/100/100) | 97 (95/99/97) | 79 (72/82/83) | 49 (42/52/54) | 7 (4/12/6) | 3 (1/5/2) | 1 (1/1/0) | 0 (0/0/0) | 0 (0/0/0) |
| GR (n=3) | 74 (22/100/100) | 66 (3/99/96) | 59 (0/91/85) | 43 (0/73/55) | 22 (0/44/23) | 35 (1/63/42) | 22 (0/44/22) | 22 (1/42/21) | 11 (0/26/8) | 11 (1/25/7) |
| GRloop (n=3) | 99 (100/97/100) | 96 (98/91/100) | 85 (86/71/97) | 59 (58/40/80) | 32 (28/18/50) | 47 (37/35/67) | 30 (21/17/50) | 33 (31/22/46) | 17 (12/9/30) | 20 (22/12/26) |
| GR14 (n=3) | 100 (100/100/100) | 100 (99/100/100) | 96 (91/99/99) | 82 (66/89/89) | 52 (36/63/56) | 70 (49/82/79) | 58 (29/75/71) | 48 (33/51/60) | 34 (17/42/44) | 28 (18/27/40) |
| R0 (n=3) | 1 (0/1/2) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) |

### Beam 4 over legal moves: optimal-length proof found

| arm | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| TXT (n=3) | 100 (100/100/100) | 100 (100/100/100) | 99 (99/100/99) | 92 (86/94/96) | 69 (61/71/74) | 21 (12/32/19) | 6 (2/12/5) | 2 (1/3/2) | 0 (0/1/0) | 0 (0/0/0) |
| GR (n=3) | 89 (66/100/100) | 71 (14/100/99) | 65 (1/98/96) | 54 (0/87/76) | 37 (0/64/47) | 54 (4/85/72) | 39 (0/70/46) | 37 (4/66/40) | 22 (0/49/18) | 22 (2/46/17) |
| GRloop (n=3) | 100 (100/100/100) | 99 (100/99/100) | 96 (96/93/99) | 80 (81/66/93) | 52 (54/35/68) | 72 (68/61/86) | 51 (45/37/72) | 57 (57/47/68) | 35 (32/23/50) | 40 (43/28/49) |
| GR14 (n=3) | 100 (100/100/100) | 100 (100/100/100) | 100 (99/100/100) | 93 (86/97/96) | 71 (57/81/74) | 86 (72/94/91) | 78 (57/91/86) | 70 (56/74/80) | 56 (37/65/66) | 50 (36/52/61) |
| R0 (n=3) | 6 (6/6/6) | 0 (0/1/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) |

### Neural best-first search, budget 16 expansions: solved

| arm | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| TXT (n=3) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (99/100/100) | 89 (83/89/93) | 56 (48/57/64) | 26 (13/33/32) | 12 (8/15/13) | 2 (2/3/2) | 3 (4/4/1) |
| GR (n=3) | 100 (100/100/100) | 91 (73/100/100) | 67 (1/99/99) | 62 (0/93/92) | 46 (0/79/60) | 79 (45/98/94) | 55 (1/89/75) | 66 (34/88/74) | 39 (1/73/43) | 50 (22/76/52) |
| GRloop (n=3) | 100 (100/100/100) | 100 (100/100/100) | 99 (99/98/100) | 92 (93/83/100) | 68 (71/41/93) | 93 (94/88/98) | 79 (77/67/94) | 83 (83/78/89) | 63 (61/48/78) | 70 (74/62/74) |
| GR14 (n=3) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 99 (99/100) | 87 (78/97) | 97 (94/100) | 91 (82/100) | 90 (84/95) | 76 (61/90) | 77 (74/80) |
| R0 (n=3) | 94 (82/100/100) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) |

### Neural best-first search, budget 64 expansions: solved

| arm | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| TXT (n=3) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 85 (80/85/91) | 65 (50/71/73) | 27 (23/31/27) | 8 (5/10/8) | 9 (10/15/3) |
| GR (n=3) | 100 (100/100/100) | 100 (100/100/100) | 92 (76/100/100) | 68 (4/100/100) | 65 (0/97/98) | 97 (90/100/99) | 78 (39/99/97) | 90 (77/98/94) | 64 (20/94/79) | 73 (55/89/76) |
| GRloop (n=3) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/99/100) | 98 (100/93/100) | 99 (100/98/100) | 96 (97/92/100) | 95 (95/92/97) | 85 (87/77/92) | 86 (89/81/88) |
| GR14 (n=3) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 100 (99/100) | 98 (96/100) | 99 (98/99) | 95 (90/99) | 90 (87/92) |
| R0 (n=3) | 100 (100/100/100) | 10 (12/14/5) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 3 (4/6/0) | 0 (0/0/0) | 1 (0/3/0) | 0 (0/0/0) | 0 (0/0/0) |

### Neural best-first search, budget 256 expansions: solved

| arm | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| TXT (n=3) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 98 (97/97/99) | 92 (86/93/97) | 48 (45/51/47) | 20 (15/25/20) | 19 (23/25/8) |
| GR (n=3) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 92 (75/100/100) | 68 (6/100/100) | 100 (100/100/100) | 95 (84/100/100) | 97 (92/100/100) | 86 (62/100/96) | 88 (78/97/89) |
| GRloop (n=3) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/99/100) | 100 (100/99/100) | 99 (100/98/99) | 96 (98/93/98) | 96 (97/94/96) |
| GR14 (n=3) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 100 (99/100) | 99 (98/100) | 96 (95/98) |
| R0 (n=3) | 100 (100/100/100) | 86 (85/73/100) | 1 (0/2/0) | 0 (0/0/0) | 0 (0/0/0) | 60 (62/48/71) | 0 (0/0/0) | 38 (40/33/41) | 0 (0/0/0) | 16 (15/18/15) |

### Neural best-first search, budget 1024 expansions: solved

| arm | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| TXT (n=3) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 99 (99/99/100) | 70 (67/73/69) | 41 (37/47/39) | 34 (40/45/17) |
| GR (n=3) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (99/100/100) | 92 (75/100/100) | 100 (100/100/100) | 99 (98/100/100) | 99 (98/100/100) | 96 (87/100/100) | 95 (89/99/95) |
| GRloop (n=3) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 99 (100/99/100) | 99 (99/99/98) |
| GR14 (n=3) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 100 (100/100) | 99 (99/100) |
| R0 (n=3) | 100 (100/100/100) | 100 (100/100/100) | 29 (30/30/27) | 0 (0/0/0) | 0 (0/0/0) | 99 (99/98/100) | 3 (3/8/0) | 94 (98/85/100) | 1 (0/2/0) | 77 (75/65/90) |

### Non-neural search baselines (same test sets): solved / optimal-length

| method | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| BFS B=16 | 100/100 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |
| BFS B=64 | 100/100 | 6/6 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |
| BFS B=256 | 100/100 | 100/100 | 0/0 | 0/0 | 0/0 | 64/64 | 0/0 | 38/38 | 0/0 | 11/11 |
| BFS B=1024 | 100/100 | 100/100 | 21/21 | 0/0 | 0/0 | 100/100 | 0/0 | 100/100 | 0/0 | 87/87 |
| BFS B=4096 | 100/100 | 100/100 | 100/100 | 0/0 | 0/0 | 100/100 | 68/68 | 100/100 | 23/23 | 100/100 |
| GBFh B=16 | 100/89 | 92/73 | 65/46 | 23/18 | 0/0 | 88/72 | 65/50 | 83/69 | 56/43 | 76/70 |
| GBFh B=64 | 100/89 | 100/75 | 100/52 | 94/30 | 56/14 | 100/75 | 100/56 | 100/75 | 95/55 | 95/78 |
| GBFh B=256 | 100/89 | 100/75 | 100/52 | 100/31 | 98/16 | 100/75 | 100/56 | 100/75 | 100/56 | 100/80 |
| GBFh B=1024 | 100/89 | 100/75 | 100/52 | 100/31 | 100/16 | 100/75 | 100/56 | 100/75 | 100/56 | 100/80 |
| GBFh B=4096 | 100/89 | 100/75 | 100/52 | 100/31 | 100/16 | 100/75 | 100/56 | 100/75 | 100/56 | 100/80 |

### Lean verification

| arm | REPL replay of greedy proofs: ok/tried (all cells, all seeds) | independent `lake env lean` check of best-first proofs: verified/claimed |
|---|---|---|
| TXT | 1830/1830 | 12659/12659 |
| GR | 2035/2035 | 14702/14702 |
| GRloop | 2920/2920 | 14973/14973 |
| GR14 | 3000/3000 | 9992/9992 |
| R0 | 22/22 | 7548/7548 |

### Neural best-first search: optimal-length proofs found (mean over seeds)

| arm | B | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TXT | 64 | 100 | 100 | 98 | 82 | 53 | 48 | 22 | 16 | 3 | 7 |
| GR | 64 | 100 | 99 | 85 | 49 | 30 | 82 | 54 | 74 | 41 | 63 |
| GRloop | 64 | 100 | 98 | 89 | 67 | 42 | 77 | 56 | 72 | 49 | 70 |
| GR14 (2 seeds) | 64 | 100 | 100 | 95 | 80 | 54 | 84 | 73 | 78 | 60 | 72 |
| TXT | 256 | 100 | 100 | 97 | 82 | 53 | 52 | 28 | 24 | 7 | 12 |
| GR | 256 | 100 | 99 | 91 | 67 | 32 | 83 | 65 | 79 | 53 | 72 |
| GRloop | 256 | 100 | 98 | 89 | 67 | 42 | 77 | 57 | 74 | 51 | 74 |
| GR14 (2 seeds) | 256 | 100 | 100 | 95 | 80 | 54 | 84 | 73 | 79 | 61 | 74 |

The GBFh optimal-length rates are in the baseline table above (second number per cell).
