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
