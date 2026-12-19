# D1-E3 · does verified symbolic supervision add proofs?

**No incremental proofs over the four fixed tactics.** The student learned to select automation more often. Its greedy solve count increased from 0 to 6/96 in both sampling seeds, below the 8/96 obtained by always trying aesop. Every S success was also an aesop success.

All arms reset AdamW from the same random-origin E1 192-byte checkpoint. They share 500 updates, batch 16, peak lr 0.0001, with two sampling seeds and identical first-half human draws. These are two continuations of one parent. The seeds do not replicate pretraining.

| Arm | Greedy verified /96 | aesop emitted /96 | Constrained top 1 | Top 2 | Padded positions, millions |
|---|---|---|---|---|---|
| H · continued human | 0, 0 | 0, 0 | 1, 1 | 5, 4 | 1.809, 1.807 |
| M · human context, matched actions | 4, 5 | 50, 50 | 7, 7 | 9, 9 | 1.752, 1.753 |
| S · verified symbolic | 6, 6 | 43, 38 | 7, 7 | 9, 9 | 1.629, 1.630 |

Results in seed order 17, 29. S draws half its examples from 98 training goals (4,000 replacements, about 41 draws per root), selecting uniformly among each goal's verified actions. All 168 eligible demonstrations recompiled independently. Recheck cost 412 summed verifier seconds on top of [acquisition](yield.md). M uses the same ordered replacement actions, sampled from real human contexts where that tactic occurred, 1,757 and 1,749 distinct replacement goals. This separates action frequency from some effects of verified examples. Goal distributions, repetition and intermediate steps still differ.

M and S target counts matched exactly, 131,619 and 128,856 by seed. H predicted 215,908 and 213,202. Updates are matched, total FLOPs are not. The small apparent advantage over M is inconclusive. The constrained rankings of M and S tie in solved count and achieve less than the best fixed pair. A prior shift explains much of the gain. There is no basis for a mathematical reasoning claim.

D1-E4 tests multiple proposals after a common automation prefix on additional development roots. It measures verification costs for repeated candidates as well as the number of unique proposals.
