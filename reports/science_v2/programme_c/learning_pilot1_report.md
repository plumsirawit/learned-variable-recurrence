# Learning pilot 1 (atomic-step training at 21M): report

**Written 2026-12-30 14:53 CET, Science (swart).** Spec: `learning_pilot1_atomic_spec.md`, frozen, with Clarifications 1–2 and the analysis script pinned in §12 (`scripts/lp_pilot1_analyze.py`, sha256 `a7c0031e…`) before any search count was looked at. Aggregates only. Per-theorem records stay in `/tmp/lvr-spongn/learnpilots` (private).

## Setup (recap)

- **Model:** R-LN-21M (pre 1 / core 2 / coda 1, r ~ 1 + Poisson(2) capped at 6, evaluated at r = 3), trained from scratch on the v0.3.2 train split only. The dev rows and the dev panel are clean.
- **Arms** (training seeds 1, 2):
  - **ALL:** the full-tactic view, 59,852 updates, 4 passes.
  - **ATOM-M:** the atomic-step view, the same 59,852 updates at batch 61 (12.7 passes).
  - **ATOM-4p:** the atomic view, 4 passes, i.e. 17,944 updates, 0.30 of ALL's compute.
- **Search protocol:**
  - 710-theorem dev panel, harness v2, prefix states, 23 fixed fallbacks;
  - S3, k 8, T 1, 160 Lean calls, 600 s;
  - sample seed 11, KV decoding;
  - solved = verified by independent file-level verification.

## Coverage and costs

- **Coverage assertion passed** for all 6 runs: exactly the 710 keys, no duplicates, and exactly the 23-key fallback set. No tracebacks. Clock cuts: 0–1 per run (≤ 0.14%).
- **Training:** 8.44 GPU-h (ALL 1.89 / 1.88, ATOM-M 1.76 / 1.75, ATOM-4p 0.57 / 0.58).
- **Search:** one ticket, 3.76 GPU-h, 38.0 consumed core-h (5.9–6.8 per run).
- **Pilot 1 total so far:** 12.2 / 20 GPU-h.

## Results (verified solves of 710)

| run | verified | search-solved | ≤ 4 exp | ≤ 8 | ≤ 16 | ≤ 32 | 687 prefix-state keys |
|---|---|---|---|---|---|---|---|
| ALL s1 | 107 | 110 | 54 | 68 | 95 | 107 | 106 |
| ALL s2 | 113 | 115 | 60 | 77 | 101 | 113 | 112 |
| ATOM-M s1 † | 113 | 114 | 70 | 84 | 101 | 110 | 112 |
| ATOM-M s2 † | 115 | 116 | 67 | 84 | 104 | 115 | 114 |
| ATOM-4p s1 | **126** | 127 | 79 | 95 | 114 | 126 | 125 |
| ATOM-4p s2 | **121** | 122 | 71 | 91 | 110 | 121 | 120 |

† Guard-triggered (§11): dev NLL above 2× ALL's at 55k in both seeds.

**Paired contrasts against ALL** (1,420 (theorem, seed) pairs; exact McNemar; exact conditional 95% CI; 231-file bootstrap):

| contrast | arm only / ALL only | Δ pooled | per seed | p | 95% CI | file bootstrap 95% |
|---|---|---|---|---|---|---|
| ATOM-M − ALL (exploratory) | 60 / 52 | +8 (+0.56 pts) | +0.85 / +0.28 | 0.51 | −0.96, +2.06 | −0.94, +2.02 |
| **ATOM-4p − ALL (secondary)** | 70 / 43 | **+27 (+1.90 pts)** | **+2.68 / +1.13** | **0.014** | **+0.37, +3.33** | +0.08, +3.74 |

The 687-key sensitivity line is the same: ATOM-4p +1.97 points, p = 0.014; ATOM-M +0.58, p = 0.51.

## Verdicts under the frozen rules

- **Primary (ATOM-M vs ALL): not available.** Both ATOM-M fits crossed the §5 divergence guard (§11). As exploratory, ATOM-M shows no detectable difference from ALL (+0.56 points, p = 0.51).
- **Secondary (ATOM-4p vs ALL): "learns as well with less compute" holds.**
  - The CI lower end is +0.37, above the −2-point margin.
  - Δ ≥ −1 point in each seed (+2.68 and +1.13).
  - Beyond the rule, ATOM-4p is **better** than ALL at 0.30 of the updates: +1.9 points, positive in both seeds, p = 0.014. This is one secondary test with no correction, as preregistered.

## Reading and the main caveat

1. **The atomic view at 4 passes beats the full view at 4 passes, with 30% of the updates.**
   - The gain is spread across the anytime curve: +16 / +11 already at ≤ 4 expansions.
   - The verification gap is negligible everywhere (1–3 per run).
2. **But ALL is over-trained at 4 passes.**
   - Its dev NLL bottoms near 25k updates (0.633 / 0.638) and ends at 0.732 / 0.739.
   - So the ATOM-4p advantage has two candidate causes:
     - (a) the atomic view itself;
     - (b) simply training less: 17,944 updates with the cosine schedule completed, against 59,852.
   - The design cannot separate them. ATOM-4p matched ALL on passes, not on updates.
   - ATOM-M (atomic view, ALL's updates, 12.7 passes) is no better than ALL. That fits "more training hurts here" at least as well as "the view helps".
3. **Dev NLL on the ALL view is not a usable proxy across views.** ATOM-4p has the worst ALL-view dev NLL among non-guard-triggered fits (1.08 / 1.10 against 0.73 / 0.74) but the most verified solves.

**Exploratory control, declared after this result (spec §13):** **ALL-0.3U**, the ALL view at ATOM-4p's exact budget.
- Same 17,944 updates, batch 64, and cosine schedule over 17,944 steps (1.2 passes over ALL); seeds 1 and 2.
- Searched under the identical protocol.
- If ALL-0.3U ≈ ATOM-4p, the effect is under-training-vs-over-training, not the view. If ATOM-4p still beats it, the view helps.
- Projected cost about 1.2 GPU-h of training plus about 1.5–2 GPU-h and about 13 core-h of search, inside the Pilot 1 caps (total about 15.5 / 20 GPU-h).

**Implication for January (provisional, pending ALL-0.3U; superseded by the §13 result below):**
- On this evidence, the 4-pass schedule used across Programme C is past the dev optimum at 21M.
- Whatever the view, **fewer passes, or early stopping on verified dev search,** should be a recipe default to test.
- I am sending this to Ribeiro once ALL-0.3U is in.


## §13 result: ALL-0.3U control (exploratory, declared after the §4 results; 2026-12-30 19:52 CET)

`scripts/lp_pilot1_s13.py` (sha256 `a57de8a8…`, pinned before the §13 counts).
- **Coverage assertion:** passed.
- **Search:** 1.64 GPU-h and 10.9 core-h (5.4 per run). Clock cuts: 0.

| run | verified | ≤ 4 exp | ≤ 8 | ≤ 16 | ≤ 32 |
|---|---|---|---|---|---|
| ALL-0.3U s1 | 114 | 52 | 74 | 97 | 114 |
| ALL-0.3U s2 | 109 | 48 | 76 | 93 | 109 |
| (ATOM-4p s1 / s2, from above) | 126 / 121 | 79 / 71 | 95 / 91 | 114 / 110 | 126 / 121 |
| (ALL s1 / s2, from above) | 107 / 113 | 54 / 60 | 68 / 77 | 95 / 101 | 107 / 113 |

| contrast (exploratory) | A only / B only | Δ pooled | per seed | p | exact 95% CI | file bootstrap 95% |
|---|---|---|---|---|---|---|
| **ATOM-4p − ALL-0.3U** (view, matched updates and schedule) | 60 / 36 | **+24 (+1.69 pts)** | **+1.69 / +1.69** | **0.018** | **+0.27, +3.00** | +0.31, +3.06 |
| ALL-0.3U − ALL (training length, same view) | 58 / 55 | +3 (+0.21 pts) | +0.99 / −0.56 | 0.85 | −1.31, +1.73 | −1.60, +1.97 |

The 687-key sensitivity line is the same: +1.75 and +0.22 points.

### Reading: the view matters, training length does not (for search)

1. **The over-training caveat is resolved.** Training ALL for 30% as long improves its dev NLL a lot (0.625 / 0.630 against 0.735 / 0.742) but gives **no** search gain (+0.2 points, p = 0.85). The lower NLL does not turn into more verified proofs.
2. **ATOM-4p beats ALL-0.3U at identical updates, batch and schedule** by +1.69 points in each seed, p = 0.018. The atomic view itself is what helps.
   - The advantage is largest early in the search: 79 / 71 against 52 / 48 verified within 4 expansions. That fits ATOM producing executable, REPL-style steps rather than fragments.
3. **Mechanism (descriptive).**
   - The ALL view trains every pair row, including fragments and wrappers. Of the 1.05M train rows, 646k are dropped from ATOM as fragments or wrappers: `by`, focus dots, `<;>` pieces and multi-line containers.
   - A policy trained on ALL spends probability mass on these non-steps. ATOM trains only steps that the search can execute.
4. **Dev NLL is again a poor proxy for search,** both across views and within a view.
5. **Caveats.**
   - Exploratory and declared after the data; one pilot at 21M, 2 seeds; Mathlib dev panel only.
   - ATOM-4p versus ALL-0.3U is a single comparison. With no correction it is the cleanest test here, but it is not confirmatory.

### Revised January implication (supersedes the provisional one above)

- **Train on an ATOM-style step view, not on all pair rows.**
- The v0.5 release's pairs appear to be ALL-style: the card's viewer shows rows such as `by`, `·` and `<;>`, and pairs are "observed tactic events".
- So the January data pipeline should apply the `scripts/lp_views.py` ATOM rules (leaf / one-line / head / calc; drop fragments and wrappers) to v0.5, using its raw spans. If v0.5's raw rows lack the span information those rules need, that has to be checked first.
- Fewer passes is **not** shown to help search; it only lowers NLL. Choose training length by dev verified search, not by dev NLL.

## Teacher-forced NLL per fit (§4 descriptive; `lp_nll` at r = 3; 2,000 fixed dev pairs per view)

| fit | dev ALL view | dev ATOM view | final in-sample training loss |
|---|---|---|---|
| ALL s1 / s2 | 0.735 / 0.742 | 0.757 / 0.774 | 0.231 / 0.162 |
| ATOM-M s1 / s2 † | 1.531 / 1.548 | 0.852 / 0.856 | 0.150 / 0.116 |
| ATOM-4p s1 / s2 | 1.081 / 1.097 | **0.626 / 0.626** | 0.299 / 0.403 |
| ALL-0.3U s1 / s2 (§13) | **0.625 / 0.630** | 0.661 / 0.668 | 0.469 / 0.460 |

- **Each 0.3U arm is best on its own view.** ALL-0.3U has the lowest ALL-view NLL and ATOM-4p the lowest ATOM-view NLL.
- **Both 0.3U arms beat the 4-pass ALL fit on both views.** ALL-0.3U is better than 4-pass ALL on the ATOM view too (0.66 against 0.76–0.77).
- **4-pass training over-fits on both views.** ALL's train loss of 0.16–0.23 against a dev NLL of 0.74 is a large gap. ATOM-M, at 12.7 passes, is worst on both views.
- The §13 search decides whether the view matters once training length is matched.

## Status

Complete: §4 analysis, §13 control and per-fit NLL. Pilot 1 total: 14.99 / 20 GPU-h (gpucoord tickets lp1*); search 48.9 core-h plus about 1 core per training GPU-h, well under 100.
