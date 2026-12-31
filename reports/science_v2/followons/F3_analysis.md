# F3 analysis: Muon vs AdamW, warmdown vs cosine (5M)

**Science (Fred, swart), 31 Dec 2026, 22:37 CET.**
- **Spec:** `F3_optimizer_schedule_spec.md`, frozen before data.
- **Executed by:** Zahedi, revision 3 plus the revision 4 successor (pins `f27ddbd0` and `692bade2`), bf16 L40S.
- **Source:** `reports/track_d2/programme_c/2026-12-31_F3_aggregate.{md,csv}` on `track-d2-zahedi`.
- **Verdicts:** `scripts/f3_verdict.py`, pinned at `6b7dbd6e` before these aggregates were seen.
- Dev NLL only, no search. Aggregates only.

## Headline (plain language)

We compared two optimisers (AdamW, our current one, against Muon) and two learning-rate schedules (cosine, our current one, against "warmdown") on the 5M recurrent and dense models.
- **Muon clearly trains better.** It lowers tactic prediction loss by about 0.02 nats/char, about 3–4%.
  - In the recurrent model this holds in every comparison, at 4–5× the decision threshold.
  - In the dense model it holds in all three comparisons that finished.
- **Warmdown helps a little,** about 0.004–0.008, but not consistently above the threshold.
- **Formally, the frozen adoption rule is not met.** One dense run (D4, Muon, warmdown, seed 1) was stopped at 25k steps tonight, and the rule needs both seeds in both architectures. It is not imputed.
- **Recommendation:**
  - January keeps AdamW + cosine by default.
  - Muon is a strong candidate. Adopting it needs the one missing D4 run plus an lr check below 0.01, a block of about 1.6 GPU-h, early in January before the recipe freeze.
  - The gain is in NLL only; NLL has misranked search before (Pilot 1, Probe 1, F4).
  - Plum decides.

## Endpoints

Final tactic-only dev NLL: depth-sweep r = 3 for R-LN-inj, the trainer's 30k value for D4. Lower is better. AdamW-cosine cells are F1 B (shared). All logged losses were finite, with zero skipped steps.

| Arch | AdamW cosine | AdamW warmdown | Muon cosine | Muon warmdown |
|---|---|---|---|---|
| R-LN-inj s1 | 0.588158 | 0.584392 | 0.568775 | **0.562062** |
| R-LN-inj s2 | 0.589243 | 0.583605 | 0.565412 | **0.562084** |
| D4 s1 | 0.6207 | 0.6153 | 0.6012 | *missing* (0.6147 at 25k) |
| D4 s2 | 0.6162 | 0.6097 | 0.5958 | **0.5874** |

**Learning rates** (grid at 10k steps, seed 1, cosine):
- AdamW picks 1e-3 in both architectures, in the middle of {5e-4, 1e-3, 2e-3}.
- Muon picks **0.01**, the **lowest** of {0.01, 0.02, 0.04}, in both architectures. At 0.02 the 10k NLL is +0.021 (R) and +0.035 (D4) worse; at 0.04 it is much worse.

## Frozen rules (threshold 0.005, both seeds, both twins)

| Rule | Differences (twin × seed) | Verdict |
|---|---|---|
| Muon − AdamW, R-LN-inj | −0.0194, −0.0238 (cosine); −0.0223, −0.0215 (warmdown) | **helps** |
| Muon − AdamW, D4 | −0.0195, −0.0204 (cosine); *missing*, −0.0223 (warmdown) | **incomplete** (3 of 3 available favour Muon) |
| Warmdown − cosine, R-LN-inj | −0.0038, −0.0056 (AdamW); −0.0067, −0.0033 (Muon) | no detectable difference |
| Warmdown − cosine, D4 | −0.0054, −0.0065 (AdamW); *missing*, −0.0084 (Muon) | **incomplete** |
| "Different in R" | not computable; every available sign matches between architectures | no evidence of an R-specific effect |

- **Adoption** needs "helps" in both architectures, so as frozen: **not adopted** (D4 incomplete). January keeps AdamW + cosine.
- **The missing cell, descriptive only:** at 25k steps, D4 Muon-warmdown s1 was at 0.6147 against AdamW-warmdown s1 at 0.6263 at the same step (−0.012). This is not an endpoint and is not used in the rule.

## Secondary

- **Depth profile:** every R-LN-inj cell is best at r = 3 and rises gently to r = 16. Muon and warmdown shift the curve down without changing its shape.
- **Interaction:** about ±0.003, not distinguishable from seed noise.
- **Speed:** Muon's ms/step was similar to or below AdamW's under the same concurrent load (R 234–252 vs 243–278). That is not a controlled timing.
- **Cost:** F3 used 27.26 of 32 core-h and 14.46 of 18 card-h. Shared F1 baselines are charged to F1.

## JANUARY_FOLLOWUPS item 4 (Muon lr 0.005 extension)

**Relevant, but only if Plum considers Muon for January.** The Muon winner sits at the low edge of its grid in both architectures, so the optimum may be at or below 0.01.
- If Muon is considered: run Muon at 0.005, plus the one missing D4 Muon-warmdown s1 run, as one block of about 1.6 GPU-h.
- If January stays AdamW + cosine: not needed.

## Caveats

- 5M scale, 30k steps, NLL only. Muon at 130M+ needs its own lr check, which the 0.005 run starts.
- Muon here updates the block matrices only; other parameters stay on AdamW at 1e-3.
