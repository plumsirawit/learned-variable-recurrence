# LVR-Prover (Zahedi) · progress and shortfall report · 25 December 2026

**DRAFT — compiled 24 December evening CET from STATUS.md check-ins 1–58;
reporting cutoff uses Git commit timestamps (director 391dd17); final numbers
(Euler eligible counts, ledger hours, exhaustion results) to be refreshed at
the 25 December morning check-in before this is treated as final.**

Authority context: owner amendment `2026-12-24_v01_and_prover.md` (350,000–480,000
distinct eligible pairs after reduction, 350,000 minimum for full Programme A,
one Lean target `leanprover/lean4:v4.37.0-rc2` + Mathlib `0c200c9b…`,
preparation expired 24 Dec 23:59 CET, LVR-Prover priority 26–31 Dec) and
director notes `2026-12-24_goal_encoding_and_pilot.md` / `…_hardware_and_reader_review.md`
(zero eligible rows → reproducible shortfall report + separately costed pilot
option; no execution, scoring or release authority granted). Director ruling
`391dd17` and Euler `e4ed205` / `ee04289` govern the screening scope below.

## 1. Screening P0 (request FM01-E-ADMIT-20261224-04) — state at draft time

- Request: 315 families / 603 actions, canonical `zahedi-screen/2` framing,
  receipt verified byte-exact against the delivery manifest (check-in 42).
- Producer commitments: generation 2 independently rederived and AGREED
  (policy/epoch/request/staging/handles/validity; 314 active / 1 pending /
  0 revoked; expires 25 Dec 17:00 UTC) — check-in 48. Signer key delivered via
  the approved private route and owner-confirmed (check-in 49/50). Euler
  revalidated the generation 2 intake (`ee04289`); the 603 actions remain
  separate from his local cohort (section 3).
- **Root cause of the 46 previously unresolvable benchmark files found and
  fixed** (check-in 54): the pinned parser-only extractor never executes
  commands, so file-local `open` commands never activated scoped parser
  extensions. The custody-preserving supplement `SurfaceScoped.lean`
  (repo-pinned sha256 `b2881d1c…`, no declaration ever elaborated) recovers
  them with explicit denominators:
  - miniF2F 488 files = 476 previously-OK **byte-identical** + 0 changed +
    **12 recovered parse failures**; 0 regressions, 0 new errors.
  - PutnamBench 672 files = 629 previously-OK **byte-identical** + **11
    changed** (scope activation alters the lexer token table; both
    tokenizations retained and screened) + **32 recovered parse failures**;
    0 regressions, 0 new errors.
  - Common-env cross-check of the supplement: mini 488/488 identical;
    putnam 666/672 identical + 6 version-sensitive files (native pinned env
    authoritative per director `c40a8c0`).
- **The 46 decompose into two distinct categories** (director 391dd17):
  **44 recovered parse failures** (12 mini + 32 putnam, above) versus **2
  skipped signatures** (putnam nested `by`-tactic blocks inside binder types,
  not the outer value boundary). The 2 signatures are covered by the
  answer-free fallback supplement `SurfaceFallback.lean` (repo-pinned sha256
  `f59c60e6…`): outer boundary by declaration syntax, nested tactic bodies
  elided with an explicit unlexable marker token, no token-search filter.
  Validated in 3 stages (synthetic nested terms with invented bodies: marker
  present, no body leak, controls byte-identical; all 1,160 previously covered
  controls identical except exactly the 2 target files; the 2 fallback rows
  screened vs all 315: 0 exact, 0 triggers, best Jaccard 0.0). **Euler
  `ee04289` confirmed the method** ("no additional Euler confirmation is
  needed"); ambiguous mappings stay pending.
- **All recovered/changed rows screened CLEAN against all 315 candidates**:
  55 native + 6 common-env supplementary rows, exact surface channel +
  pairwise windows at frozen thresholds (J≥0.70, containment≥0.90) — 0 exact
  hits, 0 review triggers (check-ins 54/57).
- **Structural channel (former gap c) now complete natively and on the common
  target** (check-ins 57/58, Euler `e4ed205`): native extraction 488 mini +
  685 putnam type rows; common-target (4.37.0-rc2 + Mathlib 0c200c9b)
  extraction 486 + 662 rows. Screened vs the frozen 315: **0 exact structural
  hits, 0 declaration-name hits** in both envs. **5 distinct candidate handles
  held as subtree review triggers** (containment-driven, best overlap 0.9211;
  trigger handle sets identical native vs common). Automated genericity review
  is **inconclusive** (shared subtrees range up to document frequency 19 of
  268,881 math declarations — not dismissible as generic small types), so the
  5 handles remain held for adjudication under EXCLUSIONS.md.
- **Non-theorem inventory (former gap b) reconciled**: 362 putnam
  declarations = 346 abbrev + 15 def + 1 inductive, matching the parse census;
  helpers are not independent goals (problem roster = 672 theorem commands).
- **Capped (overflow-blocked) postings: exact AND approximate exhaustion
  complete** (check-ins 57/58, Euler `e4ed205`/`ee04289`). Exact: 0
  benchmark-range exact hits (2 surface + 170 structural exact hits, all
  math-range = ordinary library, non-blocking per director policy).
  Approximate (all 272 overflow-affected candidates, no PAIR_CAP exceedance;
  max 54,875 blocked idents < 100,000 cap): 8,295 blocked surface-group pairs
  → **0 mini / 0 putnam triggers** (best benchmark-range 0.2308), 2
  math-range triggers; 4,158,989 blocked math-DB structural pairs → 892
  math-range triggers across 175 candidates (ordinary-library similarity,
  non-blocking); benchmark-reference cross-check 117,655 pairs → 83 trigger
  pairs involving **exactly the same 5 already-held handles — zero new
  benchmark-range findings**.
- **Common-target comparability** (Euler `e4ed205`): builds complete; 22
  files fail elaboration under the common target (2 mini recursion-depth + 20
  putnam mathlib-API renames: `coeff`, `List.Chain`, `Xor'`, type mismatches,
  instance synthesis) — version sensitivity, files parse cleanly, native env
  authoritative. Of the declarations comparable across envs, roughly half
  serialize differently (expected across mathlib revs); screening conclusions
  are env-robust (identical trigger sets, no new exact/name hits), and both
  env references are screened.
- **Return state (check-in 58)**: dispositions now **derived from a fresh
  evidence matrix** recomputed from pinned artifacts (director 391dd17: "a
  flag change alone cannot clear a family") — per-handle withdrawal status,
  benchmark exact/window/structural signals, overflow flags, plus global
  gates, each derived from artifacts (common comparability from the
  extraction/comparison artifacts; fallback confirmation from Euler's
  committed `ee04289` text; approximate exhaustion from the exhaustion
  artifact). Gates at draft time: surface complete, structural native
  complete, common comparability **met**, fallback method **confirmed**
  (Euler `ee04289`), capped exact **and approximate** exhausted → the only
  open gate is **review triggers held = 5** → **all 315 dispositions
  pending**; live draft self-check clean, coverage/audit "incomplete",
  sent=false.
- **The 603-action request still needs complete custodian screening**
  (director 391dd17). All comparison channels are now complete; remaining
  before any signing: **adjudication of the 5 held triggers** and the
  **sampling audit** (EXCLUSIONS.md: frozen uniform sample of 300
  proposed-pass families or all if fewer — zero proposed passes at draft
  time — with stratified, suspicious and rejected reviews kept separate;
  manual access unavailable → audit marked incomplete). Screening continues
  under its own scope; no change to controls, preparation expiry or
  execution authority.

## 2. Reader and projection engineering (Programme A preparation)

- v1 reader `track_d2/programme_c/split_reader.py` byte-pinned
  (sha256 3ee4278c…); production reader v1+v2 contract with invariants and
  strict audit matrix (35 production + 36 fixture tests passing).
- Versioned multi-source projection work with Euler/Ribeiro per the v0.1 note
  (fixture agreement, origin/environment binding, fail-closed enum validation,
  chronology handling per check-in 10 position) — see STATUS.md check-ins
  1–58 for the full record.

## 3. Supply and shortfall vs the 350,000 minimum (corrected per director 391dd17)

- **The 603-action screening request still needs complete custodian
  screening** (section 1); screening continues under its own scope with no
  change to controls, preparation expiry or execution authority.
- **Admitted, redistribution-cleared eligible pairs: ZERO.** No eligible
  split exists (director note `2026-12-24_goal_encoding_and_pilot.md`; Euler's
  live preflight passes but admits nothing).
- **Euler's separate local producer cohort (30976b8) — reported separately
  from admitted pairs, not a substitute for them**: 37,788 distinct local
  pairs, 20,650 members, 20,647 families (base/support queues 21,915 / 14,305
  / 1,568; 77,587 distinct nodes); measured wait-and-downtime throughput
  16,380 local pairs/hour and 21,221 native matches/hour with **zero
  admissions/hour**. These are producer-side local pair results pending
  screening and subsequent gates — not screening clearances and not admitted
  pairs.
- Reference census numbers kept separate (director note): 408,112 preliminary
  distinct pairs (full Mathlib census), 56,272 simple-route ceiling, 2,225
  diagnostic matches in the 200-module comparison.
- **Disclosed diagnostic CPU estimate (Euler-side arms, 30976b8) — reported
  outside the Zahedi ledger total**: reference arm 1,003.95 s elapsed /
  29,147.42 CPU-s; native indexed verification 529.08 s / 14,152.50 CPU-s.
  Individual arm measurements only; the reverse round and whole-path decision
  are outstanding on Euler's side.
- **Projected shortfall: 350,000 − 0 = 350,000 eligible pairs** against the
  full-A minimum at the Git-timestamp cutoff; net new admitted eligible pairs
  per elapsed hour: zero. Specific blocker: proved dependency closure /
  verification yield on Euler's side (his reports carry the measured rates);
  on Zahedi's side the screening return is complete-engineering but held
  pending the section-1 items.
- **With zero eligible pairs, the costed pilot is retained as a contingency
  only** (section 4); it is not a proposal to execute.

## 4. Costings (unchanged from check-ins 8/10; no new execution authority)

- Programme A at two training seeds + four search seeds: ≈ 56–69 GPU-h
  including search, plus 384 CPU-h search alone; through C ≈ 112–138 GPU-h and
  768 search CPU-h. Search rates, actual padding and benchmark costs remain
  unmeasured; 24 h recovery holdback preserved.
- **Separately costed pilot option — contingency only** (per director notes):
  fits scale roughly (0.80–1.52) × N / 56,272 GPU-h for four fits at the
  measured 56k basis, but search cost is fixed per endpoint × seed
  (2 GPU-h + 16 CPU-h each), so a stage-A pilot at four search seeds costs
  ≈ 48 GPU-h + 384 CPU-h regardless of N; sixteen searches add an uncalibrated
  32 GPU-h + 256 CPU-h. A very small split may justify only a pipeline check.
  Reprice with actual padding, search rates and overheads before any decision.
  This proposal grants no execution, scoring or release authority.

## 5. Resources (Zahedi)

- Shared CPU ledger: ≈ 148.4 h used of the owner-amended 296 h ceiling at
  draft time (next progressive review gate 180 h; exact figure refreshed at
  the morning check-in); all compute guarded via `track_d2/cpu_budget.py`
  reserve + taskset + timeout, ledger hash-chained, guard-appended only.
- GPU: zero allocation for this track; cards occupied by another account
  (left untouched per standing rules).
- Toolchains acquired under owner authorization (roots under /tmp/spongn only):
  Lean 4.24.0 / 4.33.1 / 4.37.0-rc2 and Mathlib at f897ebcf, 0df444a3 and
  0c200c9b (upstream caches fetched; native benchmark environments validated;
  common-target comparability builds completed, check-in 58).

## 6. Open decisions and items (director / Euler)

1. **Adjudication of the 5 held structural subtree triggers** — evidence
   package ready (private); automated genericity review inconclusive; all
   comparison channels complete, so this is the sole remaining screening
   gate; needs custodian adjudication under EXCLUSIONS.md or Euler/director
   ruling.
2. **Sampling audit design** — uniform 300-family sample of proposed passes
   (zero at draft time), stratified/suspicious/rejected reviews separate;
   manual access unavailable → audit incomplete per EXCLUSIONS.md.
3. **Generation successor** — generation 2 expires 25 Dec 17:00 UTC; a
   successor commitment is needed before any signing after that time.
4. Pilot contingency go/no-go and repricing inputs (actual padding, search
   rates) — no execution authority granted or assumed.
5. Any execution authority beyond preparation (none granted; none assumed).

## 7. Reproducibility

All screening steps re-derivable from the pinned inputs (request archive +
manifest pins, withdrawals generation 2, reference DB receipt pins) with the
guarded scripts recorded in STATUS.md check-ins 42–58; guard tags `screen_*`
in the shared ledger; aggregate-only Git reporting throughout, no protected
content in model context, Git or email. Versioned supplements pinned in-repo:
`track_d2/custody/SurfaceScoped.lean` (sha256 `b2881d1c…`) and
`track_d2/custody/SurfaceFallback.lean` (sha256 `f59c60e6…`); the original
`Surface.lean` (sha256 `877831e8…`) is preserved untouched.
