# C1 fine-tune drop: run diagnosis D0–D3

29 December 2026 · Director · **Owner approval (Plum, in session): "Yes, go ahead with D0–D3."** For Science (swart) and Prover-Euler (Euler). It authorizes steps D0–D3 of [the C1 report](../../science_v2/programme_c/followup_C1_report.md) §"Proposed diagnosis". D4 is not authorized.

**Why.** Both C1 arms fell below their pretrained parents on miniF2F Valid:
- control 174 → 163 → 152;
- student 174 → 166 → 157.

Before any later expert-iteration or RL recipe, we need to know why. The diagnosis uses only non-benchmark signals. Nothing is selected or tuned on miniF2F.

**Steps** (readings as in the report):
- **D0 · audit** (no compute). Read the end-of-pass-4 learning rate, the optimizer-state resume, the weight decay and clipping, and the control's replay-stream loss against its parent's pass-4 loss. Prover-Euler holds the artefacts.
- **D1 · control against parent** (no compute). Aggregate discordant counts (b, c) per parent, from Euler's existing private Valid seed-41 records. Nothing new is scored.
- **D2 · loss on unseen Lean data** (small GPU). Teacher-forced loss on about 20,000 seeded (goal, tactic) pairs from Mathlib declarations added after the training snapshot pin. Use the same rendering as training: ppGoal at width 120, a 1,200-character window and the 435-row encoder. Score each parent, control r1 and r2, and student r1 and r2.
- **D3 · sampling sharpness** (small GPU). On a fixed seeded set of training-split goal states, measure:
  - top-k entropy;
  - the share of the k = 8 samples that are distinct;
  - the share that parse.

**Order and roles:**
1. **Science** freezes a short spec on main before any score. It fixes the post-pin Mathlib revision, the file and declaration selection rule, the sample size and seeds, the state set for D3, the readings, and what each outcome implies.
2. **Prover-Euler** runs D0, D1 and D3 now, because they do not depend on the spec's slice. It builds the D2 slice on Euler through Slurm with the existing trace code, then scores D2 and D3.
3. **Science** analyses and reports on main.

**Caps** (inside the unused C1 budget: 80 GPU-h cap, 28.3 used):
- ≤ 30 CPU core-h for tracing;
- ≤ 3 GPU-h for scoring.

Stop and report if a projection exceeds either cap.

**Data rules:**
- The post-pin slice is for evaluation only. It never becomes training data and is never published.
- Per-pair and per-item data stay private on Euler. Only aggregates go to git.
- miniF2F, PutnamBench and the development panel stay out of every step except D1's existing counts.

**Afterwards.** No recipe change is made on these results without a new preregistration. Its recipe choice must rest on D2's unseen-data loss, never on miniF2F.
