# LVR-Prover v1, stage 1b/1c results: 2M vs ~5M, matched learning rates (AC monoid, atomic track)

Protocols: `reports/prover/stage1b_protocol.md` and `reports/prover/stage1c_protocol.md` (frozen 07:28). Report
written 15 Dec 11:45. Test: 500 goals per cell. Supervised range: n 4..6, d ≤ 6. Greedy decoding.

## Answers (lr chosen per arm × size by mean dev solve; 3e-4 won in all four)

1. **Does ~5M beat 2M?**
   - **GR: no.** GR-5M mean is below GR-2M everywhere: 72 vs 99 at n6 d4, 40 vs 64 at n7 d4. The mean is pulled
     down by seed 18, which stayed on the stage-1 plateau (16% at n6 d4) despite warmup. Seeds 17 and 19 at 5M
     reach 56–59 at n7 d4, still below the 2M mean of 64.
   - **TXT:** 5M is better at n7 (40 / 35 vs 23 / 15) but driven by one seed (81 / 83 for s17; 20 / 9–13 for the
     others). Both sizes are ~0 at n10 d4.
   - At this task size, scaling parameters is not what helps extrapolation. The GR structural prior and EI (stage
     2) matter far more.
2. **GR > TXT size-generalisation gap at 5M: yes, beyond n ≥ 8.**
   - n8 d4: GR-5M 24 vs TXT-5M 9.
   - n10 d4: 12 vs 0.
   - At n7, TXT-5M ties GR-5M on the mean (40 vs 40), but only because of seed variance in both.
3. **Learning rate:** at lr 1e-3 both 5M models fail to train in 5 of 6 runs. TXT-5M s17 and GR-5M s18 partly
   train. Earlier stage-1 results at lr 1e-3 were therefore near the stability limit for larger models.
4. **Seed fragility of GR training persists** (1 of 3 at 5M, 0 of 3 at 2M with lr 3e-4). Warmup reduces but does
   not remove it.

**Decision for the week:** stay at ~2M for synthetic AC work. The Mathlib tactic generator (M4) is already 5M,
because there the data is not the bottleneck in the same way. Scaling the synthetic prover further is not
justified by these results.

---
## Stage 1b + 1c: greedy test solve %, mean (per seed 17/18/19); dev = mean dev solve over all dev cells

| arm | lr | params | dev | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TXT2M | 1e-3 | 1.96M | 51 | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (99/99/100) | 98 (98/98/96) | 9 (10/6/12) | 4 (4/3/6) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) |
| TXT2M | 3e-4 | 1.96M | 54 | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 99 (100/99/99) | 23 (26/23/22) | 15 (14/20/12) | 3 (1/3/3) | 0 (0/0/1) | 0 (0/0/0) |
| GR2M | 1e-3 | 1.95M | 56 | 100 (100/100/100) | 97 (97/99/96) | 92 (90/97/90) | 81 (76/91/77) | 64 (56/78/58) | 44 (34/55/43) | 28 (21/38/26) | 25 (22/30/22) | 12 (11/16/9) | 12 (12/16/9) |
| GR2M | 3e-4 | 1.95M | 69 | 100 (100/100/100) | 99 (100/99/100) | 98 (98/96/100) | 94 (95/89/98) | 81 (84/72/89) | 64 (63/59/70) | 51 (49/45/59) | 42 (43/37/46) | 26 (24/20/35) | 23 (24/17/27) |
| TXT5M | 1e-3 | 4.94M | 10 | 66 (94/52/51) | 28 (67/9/8) | 10 (31/0/0) | 3 (8/0/0) | 1 (2/0/0) | 0 (1/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) | 0 (0/0/0) |
| TXT5M | 3e-4 | 4.94M | 58 | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/100) | 100 (100/100/99) | 40 (81/20/20) | 35 (83/9/13) | 9 (26/1/1) | 6 (16/0/0) | 0 (0/0/0) |
| GR5M | 1e-3 | 4.94M | 11 | 43 (16/91/22) | 23 (1/63/3) | 14 (0/43/0) | 9 (0/28/0) | 5 (0/14/0) | 8 (0/23/2) | 3 (0/8/0) | 5 (1/14/1) | 1 (0/4/0) | 2 (0/5/0) |
| GR5M | 3e-4 | 4.94M | 46 | 81 (100/44/100) | 72 (100/16/99) | 65 (96/3/97) | 63 (93/1/94) | 52 (74/0/82) | 40 (56/4/59) | 32 (49/1/45) | 24 (34/3/36) | 13 (20/1/19) | 12 (19/1/16) |

## Selected by dev (primary rule)

| arm | lr | n6d2 | n6d4 | n6d6 | n6d8 | n6d10 | n7d4 | n7d6 | n8d4 | n8d6 | n10d4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TXT2M | 3e-4 | 100 | 100 | 100 | 100 | 99 | 23 | 15 | 3 | 0 | 0 |
| GR2M | 3e-4 | 100 | 99 | 98 | 94 | 81 | 64 | 51 | 42 | 26 | 23 |
| TXT5M | 3e-4 | 100 | 100 | 100 | 100 | 100 | 40 | 35 | 9 | 6 | 0 |
| GR5M | 3e-4 | 81 | 72 | 65 | 63 | 52 | 40 | 32 | 24 | 13 | 12 |
