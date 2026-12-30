# Probe 1 conclusion for Ribeiro's January recommendation

**Written 2026-12-30 05:46 CET, Science (swart).** Full analysis: `reports/science_v2/programme_c/probe1_rsweep_report.md` (Parts A1 and B). This is an input; Ribeiro decides.

## Conclusion

**Test-time depth on existing (non-injected, r̄ = 3) R-LN checkpoints is closed at 21M and 42M.** Falsifier F1 from the opinion note is met.
- **Search (miniF2F Valid, B = 8, seed 41):**
  - 21M pooled is flat for r = 2–12 (Δ −5 to +3 against r = 3, all p > 0.6), and r = 1 hurts (−19, p = 0.011).
  - 42M pooled is flat (Δ −2 to +9, unpaired, all well inside noise). The s1 54 / s2 33 split at r = 6 is consistent with re-sampling variance, and s1's own r = 3 reference sits low.
- **NLL:** the argmin is r = 2 at 21M and **r = 1 at 42M**. No r > 3 improves NLL at either size.
- **Matched compute** (follow-up A's 8/16/32-expansion R-LN curves): every r > 3 loses to spending the same FLOPs on more r = 3 expansions, by 8–43 verified items pooled. r = 2 is at least level with r = 3 at 0.75× FLOPs.
- **Mechanism:**
  - Extra loops change *which* theorems are solved, not whether outputs are valid: discordance grows with |r − 3| while candidate validity and diversity stay unchanged.
  - At 21M the residual plateaus at 4–6% per step, and greedy r vs r + 1 agree on only 54–71% of goals.

## What this means for the January recipe

1. **Do not budget a "more loops at inference" arm** on a Programme C-style recipe, at any size. Evaluate at the training mode (r = 2–3). If cost matters, r = 2 is a free FLOP saving worth a paired check.
2. **Depth gains, if any, must come from depth training.** That means injection plus a depth-heavy curriculum, as in Pilot 2's DC-inj and Geiping's recipe, possibly with state noise (input 4).
   - The r = 4–6 cells inside the training range are already flat. The gap is not only beyond-cap drift, so injection or noise alone is unlikely to be sufficient.
   - Pilot 2 H-D1 (F2) is the first test. Its chain is queued on swart; wave-1 search results are projected for about 31 Dec, possibly after the 23:59 recommendation deadline. I will post them as soon as they exist.
3. **Scaling parameters at fixed depth training moves computation out of the loop.** 42M prefers r = 1. So a ~200M recurrent arm trained the Programme C way should be expected to behave like a shallower dense model, not a deeper one. If the January recommendation keeps a recurrent arm, I would make it injection + depth curriculum, and report it at matched FLOPs against a dense arm and against extra expansions.
4. **Spend inference compute on search width.** On these checkpoints, expansions return about +4 points per doubling, and loops return nothing.

**Caveats:**
- The 42M contrasts are unpaired until the 42M per-item join is done (requested in the report).
- The extrapolation below 8 expansions behind the r = 1–2 compute rows is flagged.
- No injection was in any probed checkpoint.
