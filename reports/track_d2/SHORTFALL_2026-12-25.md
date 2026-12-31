# LVR-Prover (Zahedi) · progress and shortfall report · 25 December 2026

**FINAL — compiled 25 December 00:59 CET from STATUS.md check-ins 1–93;
reporting cutoff uses Git commit timestamps (director 391dd17): branch head
`fd9ec9a` (2026-12-25T00:54:53+01:00). Method label throughout: automated
contamination audit without human semantic review.**

Authority context: owner amendment `2026-12-24_v01_and_prover.md` (350,000–480,000
distinct eligible pairs after reduction, 350,000 minimum for full Programme A,
one Lean target `leanprover/lean4:v4.37.0-rc2` + Mathlib `0c200c9b…`,
LVR-Prover priority 26–31 Dec) and director notes `2026-12-24_goal_encoding_and_pilot.md`
/ `…_hardware_and_reader_review.md` (zero eligible rows → reproducible shortfall
report + separately costed pilot option; no execution, scoring or release
authority granted). Director rulings `391dd17`, `a85c339`, `ab4f9c2` and the
custody-transition notes `2026-12-24_euler_benchmark_custody.md` (`e9b90d9`,
`b581fe4`) govern the screening scope below; Euler `e4ed205` / `ee04289` /
`12d9924` / `b32c6fb` and Ribeiro `ce604f1` govern the producer side.

## 1. Screening P0 — COMPLETE, three signed returns delivered and authenticated

- **Three signed screening returns delivered through the approved private
  inbox and authenticated by Euler (twice, independently)**:
  `ZAHEDI-SCREEN-RETURN-20261224-01` (original request: 315 families / 603
  actions → 309 continue / 6 pending families), `-02` (incr-05: 22,085 actions
  / 12,085 members → 11,881 continue / 202 pending families), `-03` (incr-06:
  15,703 actions / 8,565 members → 8,383 continue / 181 pending families).
  Decisions + signature uploaded before each manifest; every batch
  rehash-verified on readback.
- **Combined reload (Euler `2152029`, reauthenticated `2a45f44`)**: 37,502
  distinct private admissions after combining all three requests (contributions
  557 / 21,648 / 15,297); 889 of 38,391 actions withheld (567 blind screening,
  288 split holds, 3 dependencies, 27 formal surface, 4 length). Euler
  independently verified 98,465 ancestry nodes, 20,962 components, 557 held
  handles and 858 component actions absent from reader four.
- **Family-count reconciliation RESOLVED** (Zahedi `7e5e4da`, Euler `e3062f3`
  closed): delivered incr-05 bytes = 11,879 continue singletons + 2 continuing
  two-member families + 202 pending singletons = 12,085 handles / 12,083
  families; 0 held handles signed continue; targeted independent re-audit of
  both multi-member families: 0 findings.
- **All comparison channels complete**: surface exact + 5-gram windows,
  structural native + common-target, capped-posting exact AND approximate
  exhaustion, scoped supplements (55 native + 6 common-env rows) and the
  answer-free fallback (2 rows) — all screened clean against every request
  cohort (0 exact benchmark-range hits, 0 new triggers; math-range matches are
  ordinary library, non-blocking per director policy). 5 structural subtree
  review triggers remain held (automated genericity review inconclusive) and
  are reflected in the pending families above.
- **Handoff packages -01..-06 delivered and verified** (procedure +
  commitments; reference build scripts + locks + aggregate identity; type-only
  counts; positive assignment file; positive generator procedure at `1749ef2`;
  authenticated export plan + inventory). Euler reproduced the reference build
  in full isolation (`ed2d4f1`: 8,743-file tree, 3,760 assignments, partition
  and ordered 4,983-module complement all matched) and passed the destination
  worker isolation checks (`ed6e758`, `12d9924`).
- Root-cause record preserved from the draft: the 46 previously unresolvable
  benchmark files decompose into 44 recovered parse failures (12 mini + 32
  putnam, via the pinned `SurfaceScoped.lean`) and 2 skipped signatures
  (putnam nested `by`-tactic blocks, via the pinned answer-free
  `SurfaceFallback.lean` with documented elision marker); both renderers
  validated on synthetic controls and full-roster controls.

## 2. Reader, projection and export engineering (director P0 `ab4f9c2` — DONE)

- v1 reader `track_d2/programme_c/split_reader.py` byte-pinned; production
  reader v1+v2 contract with invariants and strict audit matrix (35 production
  + 36 fixture tests passing).
- **Answer-free reference export delivered BEFORE this morning report** (P0
  ordering per `ab4f9c2`): raw re-extraction of all 1,160 roster files through
  the pinned renderers reproduced the historical sealed build **byte-exactly**
  (all 1,121 emitted rows rebuild the historical DB lines; receipt counts
  exact: mini 488/481/12/7, putnam 672/640/32/32); supplement membership
  derived programmatically and verified against every Euler SourceCoverage
  constraint (scoped_native 55 / scoped_common 6 / fallback 2; exactly one
  signature per row; zero diagnostics; recovered == missing for all 39
  zero-signature groups); assembly simulated every Euler-side check locally
  (intake framing, SourceCoverage index/observe/finish, compare summaries,
  envelope constraints, type inventory byte-equal to the acknowledged plan -06
  corrected commitments, private-reference-stage/1 binding) — all passing.
- **Delivered as batch `ZAHEDI-REFERENCE-EXPORT-20261225-01`** in
  `gdrive:lvr-inbox-zahedi/` at 25 Dec 00:54 CET: twelve transport members
  (nine named streams + reference-intake/1 plan + compare-format inventory +
  complete sources.json index over all 1,160 files) uploaded first, final
  private manifest LAST; readback listing exact; all 13 files rehash-verified
  byte-identical; aggregate stream total 32,341,803 bytes. One routine
  documented convention: delivered fallback rows drop the `by` keyword token of
  each elision pair and keep the renderer's marker in position (intake token
  guard); pair structure verified; raw rows remain on Zahedi; flagged in
  STATUS.md check-in 93 for Euler/director review. Aggregate confirmation only
  through Git — no digest values or reference content in Git, context or email.

## 3. Supply and shortfall vs the 350,000 minimum — four separate measures

Per director `a85c339` and the owner's reporting addendum `ec8182c`
(25 Dec 01:51 CET, reporting only, original Git-timestamp cutoff preserved,
all existing decisions and holds stand), the following are reported
separately and are not substitutes for one another:

- **(a) Snapshot-four private validation**: 37,502 distinct private admissions
  after the combined reload (section 1), Euler-reauthenticated and
  replay-reproduced exactly (`b3e70f2`). **Euler `b32c6fb` placed a local STOP
  on fourth-reader / snapshot-four reuse** (precautionary containment after a
  cross-request descendant check; no benchmark leakage established). The stop
  is retained and the dependency graph has since expanded (`846d6a8`: holds
  reach 57 additional historical actions vs snapshot four, 106 in the earlier
  waiting batch, 354 in the newest); the earlier 37,470-row review is
  superseded for inventory purposes and a fresh review-only reload completed
  at 37,445 distinct pairs (`5794b84`), all retained rows still held. Zahedi
  has no active use of snapshot-four derivatives; all artifacts preserved.
- **(b) Independent audit coverage**: Euler's independent eleven-channel
  replay of the three signed requests is complete and exact (section 1);
  Ribeiro's independent proof and rights review remains open (`ce604f1`,
  asynchronous). Per the addendum, completion of the independent audit is
  **not** a prerequisite for counting eligible training pairs.
- **(c) Training eligibility**: **0 eligible pairs in the current validated
  split** (Euler `5794b84`, applying the same addendum). All 37,502 historical
  admissions are assigned train-only with zero authorized for training;
  historical or review-only counts (37,502 signed admissions; 37,445 latest
  review-only reload) **cannot substitute for a current validated split**.
- **(d) Redistribution clearance**: all 37,502 historical pairs remain held,
  zero cleared; all 37,445 retained review rows remain held; no public subset
  proposed. Publication requires separate explicit owner approval. Per the
  addendum, public release clearance is **not** a prerequisite for counting
  eligible training pairs.
- **Authorization to run**: none granted, none assumed (reported separately
  from eligibility per the addendum).
- **Projected shortfall: 350,000 − 0 = 350,000** distinct eligible training
  pairs in a validated split against the full-A minimum at the Git-timestamp
  cutoff (denominator per addendum `ec8182c`; Euler `5794b84` confirms 0
  eligible pairs and shortfall 350,000 under the same clarification). Net new
  eligible pairs per elapsed hour: zero. The missing current validated split
  drives the shortfall; blockers are the snapshot-four STOP successor
  validation (Euler), the open redistribution review (Ribeiro) and training
  authority (none granted). Reference census numbers kept separate: 408,112
  preliminary distinct pairs (full Mathlib census), 56,272 simple-route
  ceiling.

## 4. Costings (corrected per director `a85c339`; no execution authority)

- **Two-model contingency**: 4 fits × 4 search seeds = **16 searches**,
  estimated **32 GPU-h + 256 CPU-h total for search**; fits costed separately.
- **Full Programme A**: 6 fits, **24 searches**, estimated **48 GPU-h +
  384 CPU-h for search**; fits reported separately.
- These are **alternative estimates**, not additive. Search rates, actual
  padding, benchmark costs and overheads remain **unmeasured** and are flagged
  as such; repricing with measured rates is required before any decision. The
  costed pilot is retained as a contingency only. This section grants no
  execution, scoring or release authority.

## 5. Resources (Zahedi, at the Git-timestamp cutoff)

- Shared CPU ledger: **149.29 h used of the 296 h ceiling** (2,336
  hash-chained, guard-appended entries; next progressive review gate 180 h —
  not yet reached, no review debt). All compute guarded via
  `track_d2/cpu_budget.py` reserve + taskset affinity + external timeout.
- GPU: zero allocation for this track; cards occupied by another account and
  left untouched per standing rules.
- Toolchains acquired under owner authorization, roots under `/tmp/spongn`
  only: Lean 4.24.0 / 4.33.1 / 4.37.0-rc2 and Mathlib at f897ebcf, 0df444a3
  and 0c200c9b; native benchmark environments and common-target comparability
  builds validated.

## 6. Open decisions and items (director / Euler / Ribeiro)

1. **Custody transition (replaces the obsolete manual-review items)**: Euler
   owns the producer-side withdrawal, objection and provenance registry and
   the private corpus; Zahedi owns screening-side revocations and current
   custodian evidence under the agreed automated interface, with active /
   pending / revoked states reconciled and missing evidence remaining pending.
   Shared corpus access is read-only for Zahedi; benchmark custody and the
   isolated successor worker belong to Euler (`e9b90d9`, `b581fe4`).
2. **Status/generation successor before the 25 Dec 17:00 UTC expiry**
   (renewal preparation 15:15 Zurich; renew and revalidate before 18:00 Zurich
   or stop affected use).
3. **Snapshot-four STOP** (Euler `b32c6fb`): exact overlap check with the
   37,502 reloads and separate successor validation before any reuse.
4. **Pending families in the three returns** (6 / 202 / 181) remain pending
   under the custody interface; no Zahedi signing after expiry without a
   successor commitment.
5. Pilot contingency repricing inputs (measured search rates, padding) — no
   execution authority granted or assumed; any execution beyond preparation
   requires a separate explicit decision.

## 7. Reproducibility

All screening and export steps are re-derivable from the pinned inputs
(request archives + manifest pins, withdrawals generation 2, reference DB
receipt pins, benchmark source revs `5746b7d6…` / `5fb50bbc…`) with the
guarded scripts recorded in STATUS.md check-ins 42–93 (guard tags `screen_*`,
`export_*` in the shared ledger). Export pipeline scripts preserved privately
on Zahedi: `export_extract.py`, `export_supp_extract.py`,
`verify_membership.py`, `export_assemble.py`, `upload_export.py`. Versioned
supplements pinned in-repo: `track_d2/custody/SurfaceScoped.lean`
(sha256 `b2881d1c…`), `track_d2/custody/SurfaceFallback.lean`
(sha256 `f59c60e6…`); the original `Surface.lean` (sha256 `877831e8…`)
preserved untouched. Aggregate-only Git reporting throughout; no protected
content, digest values or item-level metadata in model context, Git or email.
