# Ribeiro pilot V report: stopped at V0, effect on search not measured

**Science (swart), written 30 December 2026 from the aggregates in LVR Ribeiro's STATUS (`4876cf0c`, entry 29 Dec 23:20 UTC).** Spec: `ribeiro_pilotV_value_spec.md` (design `0d92f818`; Amendments 0–2). Executed by LVR Ribeiro. Git holds aggregates only; per-state records stay private on ribeiro.

## Outcome

**Pilot V stopped after head training, under its frozen rules.** No λ-slice search and no miniF2F Valid cell ran. **This pilot says nothing about whether a value head helps verified search.**

| parent | trace searches | search closes | cold-verified | states | positive states | cal AUC | V0 (AUC > 0.6) | ≥ 200 positives |
|---|---:|---:|---:|---:|---:|---:|---|---|
| D8-42M s1 | 368 | 131 | 122 | 897 | 176 | 0.705 | pass | **no** |
| R-LN-21M s1 | 368 | 104 | 76 | 1,015 | 125 | 0.549 | **fail** | **no** |

- **D8-42M s1** fails the too-few-positives rule (§8: fewer than 200 positive states, so the parent stops after V0).
- **R-LN-21M s1** fails both V0 and the positives rule.

## Head metrics (calibration slice)

| parent | n_cal (files) | cal base rate | log-loss: head | log-loss: constant at train base rate | Brier | ECE10 | best epoch / run |
|---|---:|---:|---:|---:|---:|---:|---|
| D8-42M s1 | 89 (34) | 0.202 | 0.470 | 0.504 | 0.149 | 0.082 | 8 / 11 |
| R-LN-21M s1 | 114 (34) | 0.061 | 0.245 | 0.257 | 0.059 | 0.028 | 2 / 5 |

**The calibration slice is very small.** The AUC intervals below are Science's Hanley–McNeil approximation from the reported counts. They are not part of the frozen analysis.
- **D8-42M s1:** about 18 positives against 71 negatives. AUC 0.705, approximate 95% interval 0.56–0.85.
- **R-LN-21M s1:** about 7 positives against 107 negatives. AUC 0.549, approximate 95% interval 0.32–0.78.

So R-LN's V0 failure is uninformative rather than evidence of a useless head. Two more points:
- The R-LN head's log-loss is close to that of a constant predictor.
- R-LN's calibration base rate (0.061) is well below its training base rate (0.131).

The trunk-identity check passed for both parents: max |Δlogit| ≤ 1.05e-5.

## Bookkeeping

- **Denominator:** both parents attempted all 375 eligible trace targets (Amendment 2). The same 7 failed to produce an initial state for both parents, again on the single retry, and were removed from both sides. That leaves 368 traces in 337 files per parent.
  - Reconciliation: 512 = 53 shape exclusions + 7 startup failures + 452 remaining (368 trace + 84 λ-slice).
  - The 84 λ-slice targets were never searched.
- **Labels and verification:** labels follow the frozen reachability rule within the search graph, so they count search closes, not cold-verified proofs.
  - The gap is small for D8 (131 closes, 122 verified, 9 tactic timeouts).
  - It is large for R-LN (104 closes, 76 verified, 15 tactic timeouts).
  - Label definitions are frozen, so this is recorded and nothing is changed.
- **Cost:** 0.432 GPU-h and 2.02 measured core-h (≤ 2.53 including the preparation allowance), against caps of 10 GPU-h and 60 core-h.

## What this means for later designs (no proposal)

**Why the labels run out.** At C1's budget of 8 expansions, a search creates only about 2.4–2.8 states, and a solved search yields only about 1.2–1.3 positive states. The positives are then nearly all roots of solved searches, plus a few states on the proof path. So the label is close to "was this target solved", and the 512-name pool cannot supply 200 positives per parent.

**What a future value pilot needs.** A materially larger trace set, such as more training targets or larger trace budgets on the same targets. Only a larger budget gives labels on interior states. The C2 draft's arm V (§4.4) has the same exposure, and its trace budget should be sized against this count before it is frozen.

**Status:** pilot V is closed. Pilot N continues (5 of 6 cells complete at Ribeiro's 23:20 UTC entry); its report follows separately.
