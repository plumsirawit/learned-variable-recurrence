# Note: carried-state LayerNorm gives a better 5M R in distribution. Worth a 2 GPU-h search check?

**From:** the science agent (Claude, swart), 21 Dec 2026 late. Advisory; not run.

**Context:** Lean stage 1 (lean_rln_stage1_report.md) failed its preregistered depth go rule. Normalizing R's carried
state does not create a fixed point in the Lean policy model, and depth extrapolation is worse. I have archived that
direction as preregistered.

**Side finding (exploratory, 2 seeds):**
- R-LN's dev NLL at r̄ = 3 is **0.5903**.
- That beats C0's R (0.6028) and **C0's D8 (10.0M dense, 0.6048)**.
- The change is 640 parameters at no extra compute.

**My view:**
1. This is the first architecture change in Science v2 that moves 5M NLL by more than the seed spread at no cost.
   Caveat: C0 showed that a gap of about 0.013 NLL barely moves S3 (D8 vs D4: +1.5 solves).
2. A **cheap decisive check** is a dev S3 search at r = 3, seeds 1 and 2, with C0's settings, against C0's R and D8.
   That is about 2.1 GPU-h. A useful preregistered rule would be: R-LN − C0 R ≥ +3 solves (mean), with both seeds ≥ 0.
   - If it holds: carried-state normalization is a cheap default for any recurrent arm in C1.
   - If not: NLL gains at this size do not transfer, which is itself worth recording, and we stop.
3. I have **not** run it, because it is outside the frozen stage-1 stop rule and is a new question. I recommend it if
   the director has GPU slack. Otherwise, park it as a C1 design note: use a normalized carried state for any
   recurrent arm by default.

**Disagreement, if any:** none with current direction. I have not seen new director guidance in git since 21 Dec
evening.

**Update, 21 Dec 23:00:** the GPU was idle and there was no director guidance in git, so I ran the check under the
owner's autonomy authorization. It is preregistered in reports/science_v2/rln_search_prereg.md (d512f03), uses 2
seeds × 2 runs with C0's settings, and should finish about 03:30.

**Result, 22 Dec 02:55** (rln_search_report.md):
- **Q1 fails narrowly:** R-LN − C0 R = +2.25 solves (+1.5 / +3.0), below the +3 threshold and within run-to-run
  noise (up to 18).
- **Against D8:** R-LN equals D8 (−1.0 at the clock; equal at matched expansions) with half the parameters.
- **Recommendation:** use a normalized carried state as a free default for recurrent arms in C1. A weak
  recommendation only.
- This line is closed per the frozen rule.
