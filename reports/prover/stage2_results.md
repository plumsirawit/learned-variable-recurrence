# LVR-Prover v1, stage 2 results: verified expert iteration with a difficulty curriculum (AC monoid, atomic track)

- Protocol: `reports/prover/stage2_protocol.md` (frozen 14 Dec 22:05; amended 15 Dec 01:58 and 02:30 for the
  Lean REPL memory leak; the affected runs were restarted from scratch).
- Runs: `/tmp/lvr-spongn/runs_prover/s2[AB]_*`.
- Report written 15 Dec 10:50. Test sets: 500 goals per cell. Training range of the supervised data: n 4..6, d ≤ 6.

## Summary

1. **Q1, extension beyond the supervised range: yes, large, for competent starting models.**
   - Starting from the stage-1 GR models, 15k steps of verified EI against 15k steps of continued exact
     supervision.
   - Mean greedy solve at n ≥ 7 is 39–64% for EI vs 13–41% for supervision.
   - Per seed, at n7 d4 / n7 d6 / n8 d4 / n8 d6 / n10 d4:

     | seed | EI | supervision |
     |---|---|---|
     | 18 | 93 / 83 / 85 / 70 / 64 | 66 / 58 / 47 / 33 / 27 |
     | 19 | 85 / 71 / 71 / 47 / 48 | 52 / 32 / 24 / 11 / 9 |
     | 17 (stage-1 start never left the plateau) | 12 / 3 / 6 / 2 / 3 | 5 / 1 / 4 / 1 / 3 |

   - The EI curriculum of seeds 18 and 19 reached the top levels (n = 10, scramble 16 and 14). Seed 17 reached
     (6, 6).
   - EI needs a competent starting policy.
2. **Q2, cost in distribution: none.** Mean over seeds at n6 d ≤ 6: EI 86 / 74 / 65 vs supervision 85 / 73 / 66.
3. **Q3, bootstrapping from scratch: partly.**
   - **k = 64 demonstrations:** EI beats imitation of the same 64 demonstrations in 3 of 3 seeds. Greedy solve at
     n6 d4: 11 / 56 / 62 vs 6 / 7 / 5. Two of three seeds pass the protocol's 50% mark.
   - **k = 0:** one seed partly bootstraps (s19: 43% at n6 d4, below the 50% mark). The other two stay near zero
     after 20k steps; their curricula reached only levels 6–7, i.e. n = 5.

   This replicates D2b's pattern (k = 0 bootstrapping is seed-dependent) on a Lean-verified domain.
4. **Q4, verification:**
   - Over the 9 EI runs, Lean rejected **0** of 583,481 self-found proofs (shortest of 4 rollouts per goal).
   - All 20,360 claimed greedy test proofs of the 15 stage-2 runs were accepted by the REPL and again by
     independent compilation (`scripts/verify_proofs.py`).

## Costs

EI wall time was 12.9–29.0k s per run against 4.9–6.3k s for supervision. That is 2.1–5.9× for the same number of
gradient steps, spent on rollouts and Lean checks, and inflated by GPU sharing.

A REPL memory leak (unbounded proof-state retention) made the first EI runs unusable. It is fixed by restarting
the REPL every 20k requests and killing whole process groups (see the amendment).

## Limitations

- **The curriculum gives EI larger goals than the supervised arm ever sees.** The comparison is EI with
  unlabelled, verified larger goals against supervision without them, at equal gradient steps. A supervised
  "oracle" with exact labels on large goals was not run. On this domain BFS labels exist (expensively) up to
  n ≈ 8; on Mathlib they do not, which is the point of EI.
- **3 seeds.** One stage-1 starting model was a failed seed. Per-seed values are reported.
- **Wall-clock costs are confounded by GPU sharing.**

---
## Part A (extension from stage-1 GR)
## Results: prefix `s2A` (test sets, 500 goals per cell; mean over seeds, per-seed in brackets 17/18/19)

Training range: n 4..6 atoms, proof depth d ≤ 6. Cells n6 d8/d10 and n ≥ 7 are outside it.

### Costs

| arm | params | train s (per seed) | block applications |
|---|---|---|---|
| EI | 1.95M | 14897/29041/24271 | 4 |
| SUP | 1.95M | 6296/6329/4930 | 4 |

### Greedy decoding: proof found (`solve`, ≤ 2d+4 steps)

| arm | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| EI (n=3) | 86 (59/100/100) | 74 (25/100/99) | 65 (5/96/95) | 59 (1/90/86) | 47 (0/77/65) | 64 (12/93/85) | 52 (3/83/71) | 54 (6/85/71) | 40 (2/70/47) | 39 (3/64/48) |
| SUP (n=3) | 85 (56/100/100) | 73 (19/100/100) | 66 (4/96/97) | 60 (0/91/88) | 47 (0/79/61) | 41 (5/66/52) | 30 (1/58/32) | 25 (4/47/24) | 15 (1/33/11) | 13 (3/27/9) |

### Greedy decoding: optimal-length proof (`opt`)

| arm | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| EI (n=3) | 86 (57/100/100) | 73 (23/99/97) | 60 (4/92/85) | 43 (1/72/57) | 21 (0/40/24) | 54 (9/83/70) | 38 (2/65/47) | 46 (6/76/56) | 28 (1/52/31) | 34 (3/58/42) |
| SUP (n=3) | 85 (54/100/100) | 72 (17/99/99) | 62 (3/93/90) | 46 (0/75/64) | 24 (0/44/28) | 35 (5/62/40) | 24 (1/48/23) | 22 (3/43/20) | 12 (0/28/8) | 12 (2/25/8) |

### Beam 4 over legal moves: optimal-length proof found

| arm | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| EI (n=3) | 98 (94/100/100) | 84 (52/100/99) | 70 (14/99/96) | 54 (2/84/77) | 35 (0/61/44) | 70 (30/95/85) | 53 (7/84/69) | 63 (18/90/80) | 43 (3/75/52) | 52 (7/81/68) |
| SUP (n=3) | 97 (90/100/100) | 82 (47/100/100) | 70 (12/99/99) | 57 (2/89/81) | 38 (0/64/50) | 56 (16/83/69) | 40 (3/72/46) | 40 (12/69/38) | 23 (2/49/18) | 24 (7/47/18) |


| arm | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| EI (n=3) | – | – | – | – | – | – | – | – | – | – |
| SUP (n=3) | – | – | – | – | – | – | – | – | – | – |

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
| EI | 8713/8713 | 8713/8713 |
| SUP | 6813/6813 | 6813/6813 |

## Part B (bootstrapping from scratch)
## Results: prefix `s2B` (test sets, 500 goals per cell; mean over seeds, per-seed in brackets 17/18/19)

Training range: n 4..6 atoms, proof depth d ≤ 6. Cells n6 d8/d10 and n ≥ 7 are outside it.

### Costs

| arm | params | train s (per seed) | block applications |
|---|---|---|---|
| EI0 | 1.95M | 12899/13094/16834 | 4 |
| EI64 | 1.95M | 13802/17142/18216 | 4 |
| SUP64 | 1.95M | 6209/5774/5571 | 4 |

### Greedy decoding: proof found (`solve`, ≤ 2d+4 steps)

| arm | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| EI0 (n=3) | 35 (21/12/72) | 16 (4/2/43) | 6 (0/0/19) | 2 (0/0/7) | 0 (0/0/1) | 6 (1/0/17) | 2 (0/0/5) | 5 (0/1/13) | 1 (0/0/4) | 2 (0/0/6) |
| EI64 (n=3) | 72 (43/85/88) | 43 (11/56/62) | 19 (1/24/33) | 7 (0/8/11) | 2 (0/3/2) | 24 (4/19/48) | 10 (1/6/24) | 11 (2/8/24) | 3 (1/3/6) | 7 (1/6/15) |
| SUP64 (n=3) | 31 (34/31/29) | 6 (6/7/5) | 1 (2/1/1) | 0 (0/0/0) | 0 (0/0/0) | 3 (4/2/3) | 1 (1/0/0) | 2 (4/1/2) | 0 (1/0/0) | 2 (3/1/2) |

### Greedy decoding: optimal-length proof (`opt`)

| arm | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| EI0 (n=3) | 30 (18/8/65) | 10 (3/0/26) | 3 (0/0/8) | 1 (0/0/2) | 0 (0/0/0) | 4 (1/0/11) | 1 (0/0/3) | 3 (0/1/9) | 1 (0/0/2) | 1 (0/0/4) |
| EI64 (n=3) | 61 (36/72/76) | 25 (8/33/36) | 7 (1/9/11) | 1 (0/1/2) | 0 (0/1/0) | 15 (3/13/30) | 4 (0/4/8) | 8 (2/6/17) | 1 (0/1/3) | 5 (1/4/10) |
| SUP64 (n=3) | 27 (33/23/26) | 5 (5/5/4) | 1 (2/1/1) | 0 (0/0/0) | 0 (0/0/0) | 2 (3/1/3) | 0 (1/0/0) | 2 (4/0/1) | 0 (0/0/0) | 2 (3/1/1) |

### Beam 4 over legal moves: optimal-length proof found

| arm | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| EI0 (n=3) | 61 (54/42/86) | 21 (11/4/49) | 6 (0/0/16) | 2 (0/0/6) | 0 (0/0/1) | 13 (4/3/31) | 3 (0/1/7) | 8 (1/2/23) | 2 (0/0/5) | 4 (1/0/11) |
| EI64 (n=3) | 78 (58/88/90) | 41 (19/48/55) | 15 (3/20/20) | 3 (0/4/5) | 0 (0/1/0) | 29 (8/32/48) | 9 (0/10/17) | 20 (5/19/35) | 5 (1/5/10) | 13 (3/12/24) |
| SUP64 (n=3) | 53 (60/45/54) | 13 (17/10/11) | 2 (3/1/1) | 0 (0/0/0) | 0 (0/0/0) | 8 (11/6/8) | 1 (2/1/1) | 6 (8/3/7) | 1 (1/0/1) | 4 (7/2/4) |

### Neural best-first search, budget 0 expansions: solved

| arm | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|
| EI0 (n=3) | – | – | – | – | – | – | – | – | – | – |
| EI64 (n=3) | – | – | – | – | – | – | – | – | – | – |
| SUP64 (n=3) | – | – | – | – | – | – | – | – | – | – |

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
| EI0 | 1155/1155 | 1155/1155 |
| EI64 | 2973/2973 | 2973/2973 |
| SUP64 | 706/706 | 706/706 |
