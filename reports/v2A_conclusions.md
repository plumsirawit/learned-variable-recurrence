# Phase v2-A conclusions (final; test splits opened once, 2026-12-13 05:06 CET)

All 46 preregistered v2-A runs are finished: tasks T1–T4, models U and I, arms ans and trace, seeds 17/18/19, plus the U_long compute controls.
The sealed test splits were evaluated once, with `scripts/run_test_v2.sh`, through train_v2's `eval_test` mode.
Full tables and tests: `reports/v2A_test_results.md` (test) and `reports/v2A_results.md` (dev).
The test results agree with dev to within about 2 points everywhere.

## Final table (test, macro EM over difficulty; IID / OOD / far)

| | I-trace | I-ans | U-ans | U-trace | U_long-ans (s17) |
|---|---|---|---|---|---|
| T1 s17 | 100 / 89.7 / 30.0 | 58.9 / 32.2 / 28.8 | 49.1 / 30.8 / 31.7 | 66.5 / 30.2 / 33.0 | 64.1 / 26.3 / 27.1 |
| T1 s18 | 100 / 94.2 / 56.7 | 85.3 / 44.6 / 26.2 | 48.8 / 31.5 / 27.5 | 62.9 / 31.1 / 29.8 | |
| T1 s19 | 100 / 99.7 / 65.7 | 56.2 / 29.9 / 28.8 | 52.6 / 27.9 / 27.6 | 67.1 / 32.5 / 30.8 | |
| T2 (3 seeds) | 100 / 10.6–16.7 | 100 / 3.6–9.9 | 100 / 1.6–6.1 | 100 / 1.3–2.6 | 100 / 2.4 |
| T3 (3 seeds) | – | 65–70 / 18–22 | 64–68 / 19–22 | – | 75 / 23 |
| T4 (3 seeds) | 30–33 / 21–24 | 25–26 / 25–27 | 25–27 / 25–26 | 26–27 / 23–26 | 25 / 24 |

## Hypotheses (preregistered criteria, test splits)

- **H2a (loop + traces extrapolates): T1 PASS in 3/3 seeds; T4 FAIL in 0/3.**
  - On T1, I-trace beats U-ans by +0.59, +0.63 and +0.72 OOD, and I-ans by +0.58, +0.50 and +0.70. Every 95% CI excludes 0.
  - On T4, every arm sits at the 25% terminal floor. The preregistration requires T1 *and* T4, so H2a holds on T1 but not overall.
  - The T4 failure is a learnability failure: nothing learns the n = 16 lookup step. It is not a failure of looping as such (see v2-B below).
- **H2b (answer-only loops do not learn a reusable step): mostly supported, 8/9 seed-task cells.**
  - I-ans is within 5 points of U-ans everywhere except T1 s18, where it is +13 points; that seed learned a partial step.
  - So looping alone, without step supervision, buys little.
- **H2c (counter-dependent steps fail even with traces): supported, 3/3.** T2 I-trace OOD is 10.6–16.7%.
- **Compute control:** U answer-only with 2.5× the updates (U_long) does not close any gap.
- **Far OOD (2–4× training depth, T1):** I-trace degrades (30–66%). Diagnosis (reports/diagnostics.md): the continuous residual norm grows each iteration and acts as an implicit counter. The step is exact only while the norm stays inside the trained range.

## What v2-A says about the research question

A weight-tied loop trained with per-step supervision learns a reusable step that extrapolates in depth (T1 OOD ≈ 90–100%). An untied stack with the same supervision, or a loop without it, does not.
However, with a continuous recurrent state the step quietly depends on an iteration counter, so extrapolation is bounded (far OOD) and fails outright on tasks that need explicit counting (T2).
Exploratory v2-B (not preregistered; reports/diagnostics.md) removes the counter by passing a **discrete** state between iterations, z_t = R(z0 + E[v_{t-1}]):
- T1 then reaches 99–100% at up to 31 hops (seeds 17 and 18; seed 19 pending).
- T4 goes from the 25% floor to about 97–100% at 1k steps.
- On T4 the loop halts by itself at its fixed point.
