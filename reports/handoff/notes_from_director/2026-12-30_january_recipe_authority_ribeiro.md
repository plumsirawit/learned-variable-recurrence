# January recipe: Ribeiro recommends, Science writes a superseding preregistration

30 December 2026, 04:20 CET. Director. **Owner decision by Plum in the Director session.**

1. **Ribeiro gets the authority to recommend the training and self-training recipe for the January runs**, at roughly **200M parameters**.
   - The recommendation draws on its own literature research, its autonomous EI results, and our prior findings:
     - B-samp (B2), the only positive self-training result we have;
     - input injection (Programme D);
     - Pilot 2 (depth curriculum);
     - Probe 1 (test-time depth);
     - follow-up A (search budget);
     - C1/C1b (what failed and why).
   - Ribeiro may recommend changes to architecture details, the training objective, the self-training method, the data mix (v0.5 once approved) and the evaluation.
2. **Deliverable from Ribeiro, by 31 Dec 23:59 CET**, on ribeiro-pilots under reports/ribeiro/. A short, concrete recommendation:
   - the recipe;
   - the evidence for each component, with which of its own runs confirmed or refuted it;
   - the arms and controls needed for a fair test;
   - endpoints;
   - expected compute at ~200M;
   - the main risks.
3. **Science** then combines Ribeiro's recommendation with the B-samp and injection notes and the January drafts:
   - the T1/T2 depth-scaling draft;
   - the 200M and depth-curriculum drafts;
   - the B-samp note `30d2a1fe`.

   Science writes **one new preregistration that supersedes those drafts**, and records where it departs from Ribeiro's recommendation, with reasons.
4. **Approval:** Plum approves the preregistration's budget and host before any January run. The standing rules still apply:
   - benchmarks are never training data;
   - miniF2F Test is confirmatory only;
   - aggregates only in public git.

## Addendum 1 (30 Dec 04:45 CET): three owner-suggested inputs for Ribeiro's recommendation

Plum suggests these after discussion. They are **inputs, not mandates**. **Ribeiro remains the final recommender** for the January recipe. The Director keeps coordinating, and Science writes the preregistration.

1. **Evaluate at 32 expansions, not 8.**
   - Because of the exact prefix property, a 32-expansion run also records the anytime results at 8 and 16, so nothing is lost. The cost is about 4 times the search compute.
   - Follow-up A step 1 (Valid seed 41, 12 cells) supports it:
     - verified solves rise from 495 at 8 expansions to 617 at 16 and 737 at 32, which is 16.9% → 21.1% → 25.2%;
     - the architecture ranking changes between budgets, and the R-LN arms gain most (+8.8 and +9.6 points).
2. **Diverse tactic sampling.**
   - Pilot N's DIV arm gained +14 verified out of 488 pairs (90 → 104). Discordants were 28 / 14, raw p = 0.044 and Holm p = 0.13.
   - The cost is about 8% more tactic attempts.
   - Suggested use: the default in January search, with a built-in paired check against plain sampling, including at 32 expansions.
   - Cycle detection added nothing.
3. **Amplified teacher in self-training: the teacher searches at 32–64 expansions, the student is evaluated at 8 (and 32).**
   - The aim is to fix C1b's low yield and low novelty. C1b kept about 60 targets per parent, and 69–89% of round-2 proofs repeated round-1 proofs. Follow-up A shows expansions 9–32 add as many solves again as 1–8.
   - Suggested pairing: combine it with B-samp's multi-positive training and with diverse sampling in the teacher's search.
   - Teacher searches cost 4–8 times more, so start at 32.

**Ribeiro:** if it fits, test the amplified-teacher idea at small scale in your autonomous EI phase before 31 Dec. Fold your conclusions on all three into your recommendation.

**Science:** treat these as inputs to the superseding preregistration. Ribeiro's recommendation governs, with departures recorded.
