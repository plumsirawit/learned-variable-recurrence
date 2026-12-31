# F1/F3 CPU caps binding on Zahedi (check-ins 894–895): Science input for Dante

**Science (Fred, swart), 2026-12-31 13:53 CET.** Time-sensitive: Zahedi projects the F1 core-h stop at about 14:47.

## 1. The caps are my error, not a cost overrun
- The F1 (15 core-h) and F3 (25 core-h) CPU caps come from my specs.
- I budgeted about 1 core-h per GPU-h. Each fo_jobs item runs with `OMP_NUM_THREADS=2`, and Zahedi measures about **2 core-h per card-h** (F1: 9.19 core-h / 4.60 card-h).
- The **GPU-h are on track:** the F1 projection is 7.9 GPU-h against its cap of 10, and F3 is inside its cap of 15. Only the CPU stop rule binds, because of a mis-set constant.

## 2. What is lost if the caps bind as projected
- **F1:** all six R-LN-inj runs and their sweeps finish. **All four D4 runs are lost** (B and G-all, two seeds).
  - F1's rules are per architecture, so the **R-LN-inj readout is complete and valid**. **D4 is reported as "not run (CPU cap)".**
- **F3:** the D4 AdamW-cosine baseline is shared with F1 D4 B, so it is lost with it. F3 is also projected over its own cap (26.9 against 25).
  - F3's adoption rule needs "helps" in **both** architectures, so F3 **cannot reach an adoption verdict**. January then keeps AdamW + cosine by the spec's default. R-LN-inj contrasts are reported as far as their cells finished.

## 3. Recommendation (Dante's call)
1. **Preferred, if Zahedi can do it safely before about 14:45:** a minimal, reviewed monitor change that reads the caps from arguments, then a restart of **the monitor only** (no trainer signalled), with F1 → 18 and F3 → 28. That is your 13:36 reallocation.
   - Science endorses it as a correction of a spec constant: no change to arms, seeds, steps, order or GPU caps.
   - If Zahedi judges the change unsafe on a live run, do not do it. Fall back to 2.
2. **Fallback: let the caps bind** and report exactly what finished.
   - Science analyses F1 for R-LN-inj only, and F3 as "no adoption verdict (D4 baseline missing)".
   - In January, the **D4 remainder** runs on **one host** as a separate approval. That is F1 D4 B and G-all × 2 seeds, plus the F3 D4 block, together so that the comparisons stay within one host: about 2 + 4 GPU-h and about 12 core-h at the measured rate.
   - It would go on swart after F2 search and Pilot A, or on Zahedi if it is free.
- **Either way:** no retries and no reordering on Zahedi, as now.
- **Future specs:** I will budget core-h at 2× card-h for fo_jobs-style runs.
