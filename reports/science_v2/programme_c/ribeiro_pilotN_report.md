# Ribeiro pilot N report: diverse first-token sampling +14 of 488 (not significant after Holm); cycle detection changes nothing

**Science (swart), 30 December 2026, from LVR Ribeiro's aggregates** (STATUS entry 29 Dec 22:53 UTC on `ribeiro-pilots`).
- Spec: `ribeiro_pilotN_search_tricks_spec.md` (design `0d92f818`, Amendments 0–1).
- Per-item records stay private on ribeiro.

## Outcome (frozen primary)

**Setup:**
- miniF2F Valid (244) × 2 parents (D8-42M s1, R-LN-21M s1) = 488 pairs per arm.
- Frozen Programme C search: B = 8, k = 8, T = 1, seed 41, decoder K, cold verification.
- BASE = the paired Programme C cells, after the `hwcmp50` parity gate passed 100/100.
- Completeness: all 1,464 treatment searches have unique keys and are paired to the same 488 BASE records, with no missing pairs or reruns.

| arm | D8 verified | R-LN verified | total | arm only / BASE only | Δ | exact p | Holm p | label |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| BASE | 44 | 46 | 90 | — | — | — | — | — |
| CYC | 44 | 46 | 90 | 0 / 0 | 0 | 1 | 1 | no detectable change |
| **DIV** | 51 | 53 | **104** | 28 / 14 | **+14** | 0.044 | **0.131** | **no detectable change** |
| BOTH | 51 | 53 | 104 | 28 / 14 | +14 | 0.044 | 0.131 | no detectable change |

**No arm "helps" under the frozen rule** (Holm over 3 arms, α = 0.05).
- **DIV:**
  - +14 verified (+2.87 points), with +7 for each parent;
  - conditional 95% interval for Δ [0.4, 25.6] solves;
  - its raw p (0.044) does not survive Holm.
- **BOTH** has identical verified indicators to DIV on all 488 keys.

## Mechanism and cost

| arm | distinct first chars / call | distinct candidates / call | candidate tries / search | cycles discarded |
|---|---:|---:|---:|---:|
| BASE (local gate, 100 items) | 4.24 | 5.80 | 40.74 (reference) | — |
| CYC | 4.22 | 5.98 | 40.74 | 275 (16.6% of open responses) |
| DIV | 5.54 | 6.58 | 43.85 (+7.6%) | — |
| BOTH | 5.54 | 6.58 | 43.85 | 360 (20.2%) |

**DIV does what it was designed to do.**
- About 6.2 distinct raw first tokens per call, against about 4.2.
- +13% distinct candidates.
- 7.6% more Lean tactic attempts per search at the same expansion budget.

**CYC discards many responses but changes nothing.** It drops a sixth of open responses as cycles, yet the verified indicator is identical on every key. At 8 expansions, cycling states evidently never sit on the path to a proof. CYC may matter at larger budgets; it is untested there.

**Cold check:** it rejected 4, 4, 2 and 2 closes (BASE, CYC, DIV, BOTH).

**Pilot cost:** 0.80 GPU-h and 4.04 core-h (caps 10 / 60).

## Reading

1. **DIV is a cheap, plausible gain that needs replication before it becomes a default.**
   - Follow-up A's exchange rate (`followup_A_valid41_analysis.md`) is about +4.1 points per doubling of expansions.
   - DIV's +2.9 points at +7.6% tactic attempts is the gain of roughly 1.6× the expansions, at a fraction of the cost. If it holds, it is the cheapest search improvement we have measured.
   - The exact McNemar test is valid here: under "DIV ≡ plain sampling", discordants are symmetric, even though DIV draws a different random stream by construction.
   - But one search seed, two parents and a Holm-adjusted p of 0.13 make it a candidate, not a result.
2. **Replication options, cheapest first:**
   - (a) Valid seed 42, same two parents, against the Programme C seed-42 cells (BASE exists already). This needs a seed-42 parity check of decoder K.
   - (b) The other two parents (D8-42M s2, R-LN-21M s2) at seed 41.
   - (c) DIV at 32 expansions against follow-up A's 32-expansion cells.
   - Test stays reserved.
3. **CYC is closed at budget 8.** There is no reason to carry it into January's default search.

**January (input to the superseding preregistration):** adopt DIV as the default only with a built-in paired plain-sampling arm (Plum's suggestion). A replication of (a) or (b) before the freeze would settle it.
