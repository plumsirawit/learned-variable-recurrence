# Lean stage 2: verified dev search for R-LN by depth (preregistration DRAFT)

**Status: NOT RUN.** Stage 1 failed its go rule (G1, G2) on 21 Dec 2026, 22:55; see lean_rln_stage1_report.md. Kept for the record.
only if stage 1's go rule passes (lean_rln_stage1_prereg.md). If stage 1 fails, it is not run.

**Authority:** the owner's 21 Dec autonomy authorization. Under 6 GPU-h, so no separate approval is needed.

**Data:** dev only, the 710 dev theorems, harness v2. The Mathlib locked test, miniF2F-test and Track C reserves stay
closed.

## Runs (4 searches, each with the GPU alone, through gpucoord)

**What runs:** R-LN seeds 1 and 2 × test depth r ∈ {3, 6}. Each is one S3 re-expandable search with exactly C0's
settings (scripts/sv2_c0_eval_chain.sh, srch):
- `EXTRA='"reexpand": 2.0'`, plus `"r_test": 6` for depth 6;
- NSH = 32, STATES = prefix, GUARD = true, 120 s clock per theorem.

**C0 references, no new runs:**
- C0's R at r = 3 (s3a) and r = 6 (r6 runs), seeds 1 and 2;
- C0's D8 s3a and s3b.

**Preflight:** a bf16 CPU smoke test and one tiny search shard (5 theorems) before queuing. Preflight time is counted.

## Measures

- **Clock:** verified solves at the 120 s clock.
- **Expansion-matched:** solves within k expansions, k ∈ {1, 2, 4, 8, 12, 16, 24}, computed from the search records
  exactly as in sv2_r_depth_analysis.py.
- **Search cost:** expansions, Lean calls, clock-cut fraction.
- **Overlap:** theorems gained and lost between r = 6 and r = 3.

## Decision rules (exploratory; 2 seeds)

**P1 (primary): depth helps at matched search effort.**
- Test: solves within 16 expansions at r = 6 minus r = 3.
- Holds if the mean over seeds is ≥ +3 and neither seed is below 0.
- C0's R reference: +3 / −14 (mean −5.5).
- **Why 16 expansions:** it is the largest k that most r = 6 searches reach before the clock (C0's R r = 6 mean: 15.8
  expansions).

**P2 (the C0 gate, as preregistered): elasticity at the clock.**
- Test: mean solves(r = 6) − solves(r = 3) at the 120 s clock > 3.
- C0's R: −18.

**P3 (no in-depth cost).**
- Test: mean R-LN solves at r = 3 (clock) ≥ C0 R's mean at r = 3 (s3a, same seeds) − 3.

**Descriptive only:** R-LN against D8 (C0 gate (ii) form: R-LN − D8 ≥ −3). R-LN is not the C0 family, so this is
not a C0 verdict.

## Interpretation and next step

| outcome | what follows |
|---|---|
| P1 and P3 hold | the normalized-recurrence mechanism transfers to Lean at 5M under matched effort. Propose a bounded follow-up (e.g. r̄ or depth-cap variants, or a 10M R-LN against D8) in notes_from_science for the director and the owner |
| P1 fails | the stage-1 NLL gain does not survive search; report a negative and archive the direction for Lean |

A clock result (P2) that fails because of inference speed alone, while P1 holds, is reported as the C8 confound
(clock vs speed), not as a mechanism failure.

## Budget

- **Projected:** 4 searches × about 1.05 GPU-h (C0's r = 6 searches: 1.03 / 1.07) plus preflight ≈ 4.3 GPU-h.
- **Hard stop:** 5.0 GPU-h.
- **Lean programme total:** stage 1 about 2.05 + stage 2 ≤ 5.0 ≤ about 7. This is slightly more than the 6 GPU-h
  outlined to the owner, so the owner is told by email when stage 2 starts.
