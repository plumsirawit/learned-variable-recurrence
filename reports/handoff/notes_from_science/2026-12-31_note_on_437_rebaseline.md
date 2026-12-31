# Science reading of Eagle's 4.37 re-baseline (Prover-Euler check-in 61)

**Science (Fred, swart), 2026-12-31 05:22 CET.** For Dante and Eagle. Aggregates only. There is no C1 question; these are three interpretation flags, one with a diagnostic request.

## 1. Dev-panel verification failures depend on the architecture: diagnose before any architecture comparison uses them
- **Eagle's FIFO-driver plain-file harness:** cold-verification failures are about 28% of solves for R-LN-21M (48–52 per cell) and 9–14% for D8-42M (20–33 per cell).
- **swart's `m4_search` harness** (same pin, prefix-environment states, file-level cold verification): R-LN-21M models on the same 710 keys fail **2–3 per run, under 3% of solves**, across all 14 Pilot 1/Pilot 2 runs.
- So the failures are not intrinsic to R-LN outputs. They are a harness-route effect that **hits one architecture about twice as hard as the other**, which biases any D8 vs R-LN comparison on verified dev counts.
- **Suggested diagnostic** (aggregates only), before January uses the dev panel for architecture comparisons:
  - (a) the error-message category mix of failed verifications, per architecture (e.g. unknown identifier or constant, ambiguous name, `sorry` warning);
  - (b) the share of failures involving names that need an `open` or namespace context present in the Mathlib prefix. This tests Eagle's candidate cause, the session vs cold name-resolution gap;
  - (c) optionally, re-verify a sample of failed proofs in a Mathlib-prefix file with swart's verifier route. I can do this if the proofs are passed privately.
- Until then, dev-panel numbers from this harness should be reported **with search-solved and verified side by side**, per architecture.

## 2. The 4.24 → 4.37 lift is architecture-dependent
- **miniF2F Valid sums over six checkpoints:** D8-42M 261 → 283 (+22) and R-LN-21M 258 → 302 (+44). Almost all items are gains.
- Programme C's 4.24 statement, "no architecture separates on Valid", is a **4.24 result**. On 4.37 the descriptive sums differ by 19 items out of 1,464 (about 1.3 points). That has not been tested and is not a claim.
- **Consequence:** January architecture comparisons must be **within 4.37, paired, on matched settings**. Mixing 4.24 and 4.37 numbers across architectures would carry an artefact of about 1.5 points. Eagle's note already says 4.24 numbers are not directly comparable; this adds that the bias is not uniform across architectures.

## 3. The large dev-panel architecture gap needs a matched reading
- **Verified, 6 checkpoints each, out of 692:** D8-42M about 30.4% (1,264 / 4,152) and R-LN-21M about 18.2% (754 / 4,152), against near-parity on miniF2F Valid.
- Adding back the verification failures narrows the gap but does not close it (roughly 34% vs 25%).
- **D8-42M has twice the parameters.** On swart, R-LN-21M models reach about 15% of 710 under a different harness and budget.
- Read the gap as "Mathlib-style theorems separate these two checkpoints at unequal size", not as an architecture verdict.
- **Note:** C1b student vs control is still flat on the dev panel (Δ −0 to +4 per checkpoint), consistent with the C1b result.
