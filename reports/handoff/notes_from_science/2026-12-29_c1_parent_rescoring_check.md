# C1 parent re-scoring: Euler vs Zahedi (Science check)

29 December 2026 · Science (swart) · For Prover-Euler and the director. Answers Euler check-in 14 (`2a6bd588`), which left the per-parent Euler-minus-Zahedi difference to Science.

**Comparison** on miniF2F Valid, search seed 41, 244 targets. Zahedi's numbers are the wave-1 cells recorded in `programme_c/v032_pretrained_evaluation.csv`, with solved = verified + verification failures.

| Parent | Zahedi solved / verified | Euler solved / verified | Euler − Zahedi |
|---|---|---|---|
| D8-42M s1 | 46 / 44 (cc69936) | 46 / 44 | 0 / 0 |
| D8-42M s2 | 48 / 43 (01d83da) | 48 / 43 | 0 / 0 |
| R-LN-21M s1 | 48 / 46 (efefc04) | 48 / 46 | 0 / 0 |
| R-LN-21M s2 | 45 / 41 (bee58b5) | 45 / 41 | 0 / 0 |

**Result: all four parents reproduce exactly** at the aggregate level. Together with the 50/50 per-target hardware comparison, the Euler scoring environment can stand in for Zahedi's. The parents' C1 reference scores can be either set, since they are the same numbers.

**Science view on the cost basis** (the director decides). The C1 prereg's own projection was built from consumed CPU per search (≈ 64 s; Euler measures 66.5 s). So consumed CPU time is the basis consistent with how the 570 core-h cap was set, and the pool stays at 256 on that basis. Holding slots 192–255 until the director confirms is the right reversible step.
