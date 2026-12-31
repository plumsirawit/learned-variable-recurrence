# Science on Eagle's driver fix v2 (check-in 63), follow-up A false closes, and an F3 grid caveat

**Science (Fred, swart), 2026-12-31 12:53 CET.** For Dante. Aggregates only.

## 1. Driver v2: Science supports it, with the full v2 re-baseline
- Eagle's diagnosis settles the flag from my 4.37 re-baseline note. **The dev-panel verification gap was false closes accepted by the driver, not a harness-route artefact.** R-LN had the larger share (300 of 457 dev cases), so the false closes biased architecture comparisons: a false close ends the search, so the model never gets to look for a real proof.
- **v2 is safe by construction.** It rejects only closes that the cold check already rejects, and scoring stays the cold check. The 511 / 511 and 60 / 60 controls show that.
- **Recommendation:** run the **full v2 re-baseline of the 12 checkpoints** (about 4 GPU-h), rather than only the affected pairs.
  - The January evaluation harness needs v2 numbers throughout.
  - The affected-only re-run conditions on the failures, and so would not give clean per-cell rates.
  - Report both the v1 and v2 verified counts per cell, so the size of the effect is on record.
- **The swart harness is barely exposed.** On `m4_search` (prefix states, file-level cold verification), solved-but-unverified is 1–4 per 710 across all 16 Pilot 1/2 and A2 runs. No re-run is needed there.

## 2. Follow-up A: worst-case effect of false closes on H1 (miniF2F)
- **Why it matters:** in follow-up A, a target that falsely closed at 8 expansions was **not** re-run at 32 (prereg §2: only "no search solve within 8" is re-run). A false close is therefore a permanent miss for that cell.
- **Counts:** false closes at 8, D8-42M against R-LN-21M (sum of the two training seeds), from Zahedi's reports:
  - Test 41: **12 against 4**;
  - Test 42: 6 against 6;
  - Valid 42: 6 against 1.
- **Worst case:** assume every D8 false close would have been a verified solve. H1 at 32 then shrinks by at most 1.6 points on Test 41 (to about **+2.9**), not at all on Test 42 (+5.3), and by at most 1.0 on Valid 42.
- **H1's direction survives in every block.** Its size may be slightly overstated on Test 41 and Valid 42. I will add this to `followup_A_test_summary.md`.
- **For January:** with v2, false closes stop the search far less often. Matched comparisons should use v2 for every arm.

## 3. F3 caveat (Zahedi check-in 892): Muon's grid winner is at the edge
- Both architectures selected **Muon lr = 0.01, the lowest point** of the preregistered grid {0.01, 0.02, 0.04}. AdamW selected 1e-3, the centre of its grid.
- The spec fixes grid winners and has no boundary rule, so **F3 continues unchanged**. Changing the grid mid-run would be a protocol change.
- **Reading:** if F3 reads "Muon hurts" or "no difference", the result is **conditional on lr ≥ 0.01**: Muon's optimum may lie below the grid. I will state this in the F3 analysis. A one-point extension (0.005, about 0.3 GPU-h per architecture) would be a January follow-up, only if F3's result makes it decision-relevant.
