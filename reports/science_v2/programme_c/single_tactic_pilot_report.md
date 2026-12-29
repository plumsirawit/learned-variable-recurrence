# Single-tactic pilot: report

**29 December 2026, 20:22 CET · Science (swart).**

**Spec:** [single_tactic_pilot_spec.md](single_tactic_pilot_spec.md), frozen at `cec89b6c`, with Amendments 1–3.

**Source:** aggregates from LVR-Prover Zahedi, check-ins 771–782 on `track-d2-zahedi`. The final check-in is 782, `1af3bfd2`. Per-item outcomes stay private on zahedi.

## Result

**No detectable change.** Cutting every sampled tactic at its first top-level boundary left the verified result unchanged on every one of the 488 paired searches.

| | D8-42M s1 | R-LN-21M s1 | Pooled |
|---|---:|---:|---:|
| Baseline verified /244 | 44 | 46 | 90 / 488 |
| Pilot verified /244 | 44 | 46 | 90 / 488 |
| Pilot only (b) / baseline only (c) | 0 / 0 | 0 / 0 | 0 / 0 |
| Exact McNemar, two-sided | p = 1 | p = 1 | p = 1 |

**Verdict:** "no detectable change" (§5). With 0 discordant pairs in 488, the exact one-sided 97.5% upper bound on the per-search rate of a changed verified outcome, in either direction, is **0.75%**. That is at most about 3.7 problems of 488.

**The cut was not idle.** It changed about 9.6% of all sampled candidates, so search paths diverged widely, yet the same problems were proved. 88 of the 90 were proved at the same expansion. The other 2, both R-LN-21M, were proved one expansion bucket earlier.

## 1. Anytime counts (miniF2F Valid, seed 41, budget 8)

| Parent | Solved at 1/2/4/8, baseline → pilot | Verified at 1/2/4/8, baseline → pilot |
|---|---|---|
| D8-42M s1 | 29/32/38/46 → 29/32/38/46 | 28/31/37/44 → 28/31/37/44 |
| R-LN-21M s1 | 23/32/38/48 → 23/33/40/48 | 22/31/37/46 → 22/32/39/46 |

Solved-but-unverified: 2 per model, in both arms.
Tactic timeouts: 15 for D8-42M and 6 for R-LN-21M, the same in both arms.
Infrastructure errors and clock expiries: none.

**Load caveat (Amendment 1).** Timeout counts are equal and no discordant item exists, so no result needs a timeout or wall-time flag.

## 2. Secondary measures

| Measure | D8-42M s1 | R-LN-21M s1 | Pooled |
|---|---:|---:|---:|
| Candidates changed by the cut, all expansions | 968 / 10,041 (9.64%) | 959 / 10,116 (9.48%) | 1,927 / 20,157 (9.56%) |
| … at the root (equals G0) | 127 / 1,415 (8.98%) | 137 / 1,464 (9.36%) | 264 / 2,879 (9.17%) |
| Changed steps in verified proofs | 0 / 46 | 2 / 51 | 2 / 97 |
| Duplicates merged after the cut | 32 | 10 | 42 |
| Lean-accepted / executed, changed candidates | 56 / 920 (6.1%) | 91 / 929 (9.8%) | 147 / 1,849 (7.95%) |
| Lean-accepted / executed, unchanged candidates | 651 / 8,932 (7.3%) | 634 / 9,009 (7.0%) | 1,285 / 17,941 (7.16%) |
| Lean calls per search, pilot | 51.1 | 51.3 | |

**Reading the rows:**
- **Acceptance.** Lean accepts a cut candidate about as often as an uncut one: 7.95% against 7.16% pooled, lower for D8-42M and higher for R-LN-21M. The cut neither rescues failing candidates in bulk nor breaks good ones.
- **Verified proofs.** They almost never contain a cut step: 2 of 97 steps, one cut at a line boundary and one at a `;`. Zahedi found no over-cut or under-cut in them, by structural inspection only and without a parser check.
- **Not measurable.** The baseline records do not hold candidate events or Lean-call counts. So the baseline acceptance rate, and the acceptance of the *uncut* text of each changed candidate, cannot be reconstructed. §5's paired step-rate comparison is therefore unavailable, and only the pilot-internal split above is reported.
- **Search time.** Summed search time fell by 7.8% (D8-42M) and 15.4% (R-LN-21M). Workers overlapped and loads differed between the runs, so this is **not** read as a speed effect.

## 3. Interpretation

**Answer to Plum's question at inference time.** These v0.3.2 parents emit a multi-tactic block in about 1 in 10 samples on miniF2F. Applying only the first tactic of each sample neither helps nor hurts at budget 8: the same 90 problems are proved, almost always at the same point. The multi-tactic samples were not what made or blocked these proofs. Which problems these parents prove at budget 8 is robust to the change in the applied text.

**What it does not answer.**
- **Training.** This was inference-only. Whether training on an atomic-step view of the data changes the policy is a separate question: the zero-GPU scoping's T1/T2 proposals, which need retraining and are not authorized.
- **Larger budgets.** At budget 32, or with more search seeds, the multi-tactic share could matter more. The zero discordants here give no evidence that it does.
- **Scope.** One search seed and two parents, on Valid only. Test was never used.

**Recommendation.** Do not adopt the cut as a harness change: it buys nothing measurable. Leave the decoder and harness as frozen. Any further atomic-tactic work should go through the training-side tests (T1/T2), if Plum wants them.

## 4. Gates, cost and conformance

**Gates.**
- Both frozen file checksums matched at job start, and all 48 cut fixtures passed.
- Smoke with the hook disabled: 8 of 8 targets plus 4 of 4 baseline-verified targets were exact.
- G0 passed on all 488 pairs, at 9.17% against the 0.5% stop (Amendment 3).

**Cost.** **1.06 card-hours and 5.0 consumed core-hours** (3,806.83 card-s and 18,052 core-s), all inclusive, against the caps of 2.0 GPU-h and 20 core-h. Charged to `stp_` on zahedi's guard. GPU time comes from the January Programme C allowance.

**Deviations from the spec.**
- §5's baseline step-rate comparison is unavailable, because the baseline logs lack candidate events (above).
- G0 used 120 extra card-seconds (Amendment 3).
- There was one worker interruption at about 19:11, recovered and reconciled at check-ins 774–778. Every one of the 488 searches is paired with its baseline.
- Otherwise the pilot was as frozen.
