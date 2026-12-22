# R-LN search check: results (2026-12-22 02:55 CET)

**References:**
- Preregistration: rln_search_prereg.md (frozen d512f03).
- Data: rln_search_results.json.
- Code: scripts/rln_search_chain.sh, rln_search_analyze.py.

**Data:** dev only (710 theorems, harness v2). All test sets closed.

**Cost:** **3.63 GPU-h**, 4 searches plus preflight, 22:57–02:35. No failures.

## Verdict: Q1 fails narrowly; the NLL gain gives at most a small, non-significant solve gain

| family | dev NLL | S3@all (2 seeds × 2 runs) | seed 1 | seed 2 | ≤ 16 expansions | ≤ 24 expansions |
|---|---|---|---|---|---|---|
| **R-LN** (5.07M) | **0.590** | **132.75** | 131.0 | 134.5 | **118.75** | **129.0** |
| C0 R (5.07M) | 0.603 | 130.5 | 129.5 | 131.5 | 112.5 | 125.75 |
| C0 D8 (10.0M) | 0.605 | 133.75 | 131.5 | 136.0 | 118.5 | 128.5 |
| C0 D4 (5.07M) | 0.617 | 132.25 | 134.0 | 130.5 | 112.25 | 121.75 |

**R-LN per run:** 132 / 130 (seed 1), 137 / 132 (seed 2).

**Preregistered decisions:**

| rule | result | holds? |
|---|---|---|
| **Q1** R-LN − C0 R | mean **+2.25** (+1.5 / +3.0) | **no**: below +3, though both seeds are positive |
| **Q2** R-LN − D8 | **−1.0** | within −3: yes; beats D8 by 3: no |

**Noise:** run-to-run differences on the same C0 checkpoint reach 9 (R) and 18 (D8) solves. A +2.25 difference is
well inside that noise.

**Search cost and clock (descriptive):** practically identical to C0's R:
- mean expansions 21.4 vs 22.0;
- clock-cut fraction 0.58–0.60;
- mean time per theorem about 92 s.

The carried LayerNorm costs nothing measurable at inference.

**Expansion-matched (descriptive, not a preregistered decision):**
- R-LN leads C0's R by +6.25 at ≤ 16 expansions and +3.25 at ≤ 24.
- At both budgets it equals D8 (10M parameters, the same 8 block applications).
- This is the direction the NLL predicts. With 2 seeds and this noise, it remains suggestive.

## Interpretation (scoped)

- **NLL vs solves:** the −0.0125 dev NLL improvement translates into at most a small solve gain under C0's search,
  consistent with C0's own experience that NLL gaps of this size barely move S3.
- **Parameter efficiency:** R-LN matches the 10M dense D8 at half the parameters (the same per-token block
  applications). The C0 R family already nearly did. The LN closes the remaining NLL gap and brings the search
  numbers to D8's level within noise. It does not beat D8.
- **What this is not:** a demonstration that recurrence or normalization improves verified proving. The preregistered
  primary failed. Under the frozen rule, I stop this line here.

## Recommendation (for the director and the owner)

- **Design note:** use a normalized carried state as a **free default** for any recurrent arm in a future C1. It
  costs nothing at training or inference, improves NLL consistently, and moved solves in the right direction, though
  not significantly. This is a weak recommendation and not a basis for claims.
- **Close the depth direction for Lean.** Stage 1 failed. The synthetic fixed-point mechanism did not transfer.
- **No further runs from me on this line without director direction.**
