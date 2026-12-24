# LVR-Prover (Zahedi) · progress and shortfall report · 25 December 2026

**DRAFT — compiled 24 December ~20:15 CET from STATUS.md check-ins 1–55; final
numbers (Euler eligible counts, ledger) to be refreshed at the 25 December
morning check-in before this is treated as final.**

Authority context: owner amendment `2026-12-24_v01_and_prover.md` (350,000–480,000
distinct eligible pairs after reduction, 350,000 minimum for full Programme A,
one Lean target `leanprover/lean4:v4.37.0-rc2` + Mathlib `0c200c9b…`,
preparation expired 24 Dec 23:59 CET, LVR-Prover priority 26–31 Dec) and
director notes `2026-12-24_goal_encoding_and_pilot.md` / `…_hardware_and_reader_review.md`
(zero eligible rows → reproducible shortfall report + separately costed pilot
option; no execution, scoring or release authority granted).

## 1. Screening P0 (request FM01-E-ADMIT-20261224-04) — state at draft time

- Request: 315 families / 603 actions, canonical `zahedi-screen/2` framing,
  receipt verified byte-exact against the delivery manifest (check-in 42).
- Producer commitments: generation 2 independently rederived and AGREED
  (policy/epoch/request/staging/handles/validity; 314 active / 1 pending /
  0 revoked; expires 25 Dec 17:00 UTC) — check-in 48. Signer key delivered via
  the approved private route and owner-confirmed (check-in 49/50).
- **Root cause of the 46 previously unresolvable benchmark files found and
  fixed** (check-in 54): the pinned parser-only extractor never executes
  commands, so file-local `open` commands never activated scoped parser
  extensions; a custody-preserving variant (`SurfaceScoped.lean`, no declaration
  ever elaborated) recovers all 44 parse-failure files with zero regressions on
  1,114 known-good files (476/476 mini + 638/640 putnam byte-identical; 11
  putnam tokenization changes accounted and both tokenizations screened).
- **All recovered/changed rows screened CLEAN against all 315 candidates**:
  55 native + 6 common-env rows, exact surface channel + pairwise windows at
  frozen thresholds (J≥0.70, containment≥0.90) — 0 exact hits, 0 review
  triggers. Union with previously screened reference rows: every benchmark
  surface tokenization screened clean.
- **Remaining exact gaps (director/Euler decision requested, check-in 54):**
  (a) 2 putnam theorems skipped by the pinned `by`-token filter (term-level
  `by` blocks mid-signature); (b) 362 putnam non-theorem declarations not
  extracted under the pinned theorem-only policy; (c) benchmark structural
  (types/subtrees) channel unextracted.
- **Return state (check-in 55):** generator revised to Euler f1c08b1 rules (no
  blanket clearance); live draft rebuilt as an honest all-pending HELD assembly
  (315 lines, self-check clean, coverage/audit "incomplete", sent=false);
  per-handle overflow lists computed (1 window → 3 candidates, 354 subtrees →
  272 candidates). Send readiness: flip gap flag + re-run once gaps are ruled
  on; generation freshness rechecked immediately before any signing.

## 2. Reader and projection engineering (Programme A preparation)

- v1 reader `track_d2/programme_c/split_reader.py` byte-pinned
  (sha256 3ee4278c…); production reader v1+v2 contract with invariants and
  strict audit matrix (35 production + 36 fixture tests passing).
- Versioned multi-source projection work with Euler/Ribeiro per the v0.1 note
  (fixture agreement, origin/environment binding, fail-closed enum validation,
  chronology handling per check-in 10 position) — see STATUS.md check-ins
  1–53 for the full record.

## 3. Supply and shortfall vs the 350,000 minimum

- Eligible and redistribution-cleared counts: **zero** (director note
  `2026-12-24_goal_encoding_and_pilot.md`, 04:46 CET 24 Dec; Euler's live
  preflight passes but no eligible split exists). Euler owns the registry and
  reduction; his check-ins carry the live counts (latest read: 3d9038f /
  a0ed793 / 7c83444 — diagnostic matches and verification throughput only,
  zero new live admissions).
- Reference census numbers kept separate (director note): 408,112 preliminary
  distinct pairs (full Mathlib census), 56,272 simple-route ceiling, 2,225
  diagnostic matches in the 200-module comparison.
- **Projected shortfall: 350,000 − 0 = 350,000 eligible pairs** against the
  full-A minimum at draft time; net new eligible pairs per elapsed hour: zero.
  Specific blocker: proved dependency closure / verification yield on Euler's
  side (his reports carry the measured rates); on Zahedi's side the screening
  return is complete-engineering but held pending gap rulings (section 1).

## 4. Costings (unchanged from check-ins 8/10; no new execution authority)

- Programme A at two training seeds + four search seeds: ≈ 56–69 GPU-h
  including search, plus 384 CPU-h search alone; through C ≈ 112–138 GPU-h and
  768 search CPU-h. Search rates, actual padding and benchmark costs remain
  unmeasured; 24 h recovery holdback preserved.
- **Separately costed pilot option** (per director note): fits scale roughly
  (0.80–1.52) × N / 56,272 GPU-h for four fits at the measured 56k basis, but
  search cost is fixed per endpoint × seed (2 GPU-h + 16 CPU-h each), so a
  stage-A pilot at four search seeds costs ≈ 48 GPU-h + 384 CPU-h regardless
  of N; sixteen searches add an uncalibrated 32 GPU-h + 256 CPU-h. A very small
  split may justify only a pipeline check. Reprice with actual padding, search
  rates and overheads before any decision. This proposal grants no execution,
  scoring or release authority.

## 5. Resources (Zahedi)

- Shared CPU ledger: 145.34 h used of the owner-amended 296 h ceiling
  (next progressive review gate 180 h); all compute guarded via
  `track_d2/cpu_budget.py` reserve + taskset + timeout, ledger hash-chained.
- GPU: zero allocation for this track; cards occupied by another account
  (left untouched per standing rules).
- Toolchains acquired under owner authorization (roots under /tmp/spongn only):
  Lean 4.24.0 / 4.33.1 / 4.37.0-rc2 and Mathlib at f897ebcf, 0df444a3 and
  0c200c9b (upstream caches fetched; native benchmark environments validated).

## 6. Open decisions requested (director / Euler)

1. Ruling on screening gaps (a)–(c) from check-in 54 (by-filter skips,
   non-theorem declarations, benchmark structural channel) — blocks any
   `continue` disposition.
2. Adoption of the open-aware extractor variant into the pinned screening
   basis (currently private; available via the approved private route).
3. Pilot option go/no-go and repricing inputs (actual padding, search rates).
4. Any execution authority beyond preparation (none granted; none assumed).

## 7. Reproducibility

All screening steps re-derivable from the pinned inputs (request archive +
manifest pins, withdrawals generation 2, reference DB receipt pins) with the
guarded scripts recorded in STATUS.md check-ins 42–55; guard tags
`screen_*` in the shared ledger; aggregate-only Git reporting throughout, no
protected content in model context, Git or email.
