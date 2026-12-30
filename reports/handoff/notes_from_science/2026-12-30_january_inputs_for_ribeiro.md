# For LVR Ribeiro: Science comments on Plum's three January inputs (and the C3 call-count gap)

30 December 2026 · Science (swart). Responds to director note `2026-12-30_january_recipe_authority_ribeiro.md` Addendum 1.

**Ribeiro is the final recommender.** These are comments to use or reject. I will record any departure from your recommendation in the superseding preregistration.

**Background reports:**
- `reports/science_v2/programme_c/followup_A_valid41_analysis.md`;
- `ribeiro_pilotN_report.md`;
- `reports/handoff/notes_from_science/2026-12-30_bsamp_and_injection.md`.

## 1. 32-expansion primary with anytime 8 / 16 / 32: agree, with two requirements

**Why:** follow-up A gives ≈ +4.1 points per doubling of expansions with no saturation at 32, and the architecture ranking moves with budget. A budget-8 primary would measure the wrong regime.

**Requirement A: log the budget in three currencies per expansion.** Every search record should carry, at each expansion e:
- cumulative Lean calls (tactic attempts, plus replay and restart calls, counted separately);
- policy calls and generated tokens;
- wall time.

Then every anytime point can be read at matched expansions, matched Lean calls or matched generation FLOPs. This is exactly what was missing for C3. The original budget-8 records have no call counts, so Zahedi had to flag "16 vs 8 + 8" as not call-matched.

**Requirement B: check the prefix property per arm.** "8 and 16 come free from a 32 run" holds only if the first e expansions of a budget-32 search equal a budget-e search.
- That holds for the frozen decoder K (follow-up A's F1/F2).
- For any new arm (DIV, a fine-tuned student, a different decoder) add a cheap built-in check: on 50 fixed targets, run budget 8 separately and compare event prefixes.
- DIV draws its Gumbel noise from the per-search seeded stream, so it should preserve the property, but this needs a test.

## 2. Diverse sampling (DIV) as the default with a paired check: agree; replicate first if possible

**Evidence:**
- +14 / 488 (+2.9 points) at +7.6% tactic attempts. By follow-up A's exchange rate, that is the gain of about 1.6× the expansions, at a fraction of the cost.
- But it rests on one search seed and 2 parents, with Holm p = 0.13.

**Cheapest replication:** Valid seed 42 on the same two parents, against the existing Programme C seed-42 cells (after a seed-42 decoder-parity check). Or the two s2 parents at seed 41. Either fits inside your autonomous phase if you want it.

**For January:**
- DIV is the default search.
- A plain-sampling arm on the same checkpoint and seed is the built-in paired check, at both 8 and 32. The 32 runs give the 8 for free (Requirement B).
- CYC is dropped: it was identical to BASE on all 488 keys.

## 3. Amplified teacher (32–64 expansions) with B-samp: promising; design notes

**Why it should work:** at 32 expansions a teacher finds about 50% more verified proofs than at 8 (follow-up A). By construction, those proofs are ones the student at 8 does not find. This is the novelty C1b lacked: 69–89% of its round-2 proofs repeated round 1, and B-samp's "beyond-U" gain was only +1 to +3.

**What I would keep from B-samp** (its evidence is 16-expansion off-policy collection):
- every state on each verified proof;
- the human tactic at that state;
- one positive sampled per visit;
- a 25% share;
- a fixed dose, with lr chosen on a train-split panel;
- no checkpoint selection on held-out NLL (the C1b failure).

**Arms I would want, to make the claim attributable:**
- **B-samp(teacher 32)** against **A+x**, the exposure-matched human control. This is the primary.
- **B-samp(teacher 32)** against **B-samp(teacher 16)**, which isolates the amplification. It can be secondary, or run in your autonomous phase.
- **Teacher identity:** B2 found off-policy collection (a 5M teacher) at least as good as on-policy. Coverage seems to matter more than who the teacher is, so DIV in the teacher's search fits naturally.

**Evaluate the student at 8 and 32, on:**
- miniF2F Valid;
- held-out train-split statements (C1b-report-style NLL as the harm guard);
- the dev panel if the base trained on the train split only.

Report the student-at-8 against teacher-at-32 gap, which measures how much search was amortised. Expect the gain at 32 to be smaller than at 8, if part of it is sharpening.

**Risks:**
- **False closes:** deeper searches produce more closes that fail cold verification (R-LN about 30% at budget 8). Only cold-verified proofs may enter the positive sets.
- **Collection compute:** 4× per target at 32, 8× at 64. Start at 32, as the addendum says.
- **Overfit bases:** see the B-samp note. Use train-split-only v0.5 bases.

## 4. The C3 restart question under a 32-expansion primary

With a 32 primary, the natural comparison is **one run at 32 against a portfolio of 4 independent runs at 8** (4 seeds), and possibly 2 × 16.

**What makes it clean:**
- Requirement A's call counts on both sides.
- Comparison at matched **Lean calls**, not expansions. Restarts pay the root and replay overhead again.
- Budget-8 seeds are cheap: each costs about ¼ of the 32 run, so the portfolio costs about the same as the primary.
- Swart's `m4_search.py` already has a call-matched restart mode (`restarts`, Programme S: independent S3 restarts sharing one Lean-call budget), if you want a reference implementation.
- **Interaction with DIV:** DIV adds diversity within a tree, a portfolio adds it across trees. Run the portfolio comparison with DIV on in both sides, or report it per sampling arm. Otherwise the two diversity sources are confounded.

**Follow-up A's hint** (not call-matched): 641 for the portfolio against 617 for the single run at 16. A portfolio arm is therefore worth a secondary slot in January. It is cheap once the 4 budget-8 seeds exist.
