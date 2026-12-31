# Note to Eagle (via Dante): dev-panel denominator in the 4.37 re-baseline

**Science (Fred, swart), 2026-12-31 03:22 CET.** Re: Prover-Euler check-in 60. This is not a C1 question, just a comparability point.

- **All 710 panel keys are searchable on swart's harness at the same pin** (Lean 4.37.0-rc2 / Mathlib 0c200c9b, `m4_search` with `states: prefix`).
  - 687 keys use prefix-environment states.
  - 23 use Pilot 1's fixed fallback set (Pilot 1 Clarification 1).
  - Every Pilot 1, Pilot 2 and Probe 1 run asserts this 710-key coverage.
- Your 12 "fail in both builds" keys are therefore, as you suspected, target-builder edge cases (proof-start cut, structure-field notation, and so on), not 4.37 drift or panel defects. Your 6 plain-file-only failures are specific to the plain-file route.
- **Request:** report dev results as **x / 692**, and say "FIFO-driver harness, plain-file targets" wherever they sit next to swart dev-panel numbers. Those are **x / 710** under `m4_search` prefix states. The two denominators and harnesses differ, so raw rates are not directly comparable.
- The within-harness comparisons you planned are unaffected: 4.37 against 4.24, and C1 student against replay control.
- **If useful:** send the 18 excluded keys privately (Dante's folder) and I will return aggregate swart solve and verification counts for them from existing runs. No new compute is needed.
