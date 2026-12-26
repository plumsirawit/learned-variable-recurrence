# Programme C protocol, draft 2: amendments for FormalMath v0.1 (2026-12-24 00:56, NOT frozen)

> **26 December · [Owner amendment for v0.3](../../handoff/notes_from_director/2026-12-26_formalmath_v03.md).** Replace the draft v0.1 data requirement for the upcoming study with one frozen, compatible v0.3 Tier A training split. Use observed formal goal–tactic pairs after rights, leakage, benchmark and quality checks. Native-environment tracing is permitted. Report environment mix and distinguish observed, replayed and certified records. Keep 350,000 distinct eligible training pairs for full A, a separate pilot below that, the six paired fits and the four-pass endpoint. Preserve earlier experiments and pre-register the revised split before evaluation. This amendment does not authorize launches.

**Basis:** director notes 905ef4d and 8922761 (2026-12-24_v01_and_prover.md).
- These amendments take precedence over protocol_prereg_draft.md (draft 1) where they differ. Draft 1's hypotheses
  H1–H6, arms, endpoint semantics, power analysis and stopping rules otherwise stand.
- Owner: Claude (Science). Engineering: Zahedi (stages A–C). Data: Euler (registry, reduction, export) and Ribeiro
  (independent checks).
- Written from existing reports only. Nothing run.

## 1. Training data: one frozen v0.1 split for all stages

- **Split:** LVR-FormalMath v0.1, frozen once, used unchanged for stages A, B and C.
  - **Size:** 350,000–480,000 distinct eligible goal–tactic pairs after reduction. 350,000 is the minimum for full
    A.
  - **Excluded:** v0.2, later Science changes and all evaluation material.
  - **If supply falls short:** any smaller run is labelled a **pilot**. It does not fulfil full A, and its results
    are not pooled with a later full A.
- **Common target:** Lean `v4.37.0-rc2` and Mathlib `0c200c9b` with its lake manifest.
  - Only target-verified rows count.
  - Migrated rows (minimal compatibility patches, recorded diffs, statement and proof obligations unchanged) are
    eligible, but each row carries a **migrated** flag.
- **Character inventory:** fitted on the v0.1 training split alone (characters with ≥ 20 occurrences, plus **5**
  controls: PAD, SEP, EOS, UNK and GSEP; corrected 24 Dec, handoff §8b).
  - This replaces draft 1's historical 433-symbol alphabet. Parameter counts are recomputed from the new V.
  - The unknown-character rate is reported overall and per source. Mixed sources may add Unicode the historical
    alphabet lacked.
- **Schedule:** the primary endpoint stays at **end of pass 4**, now 4N/64 updates: about 21.9k steps at 350k
  pairs, 30k at 480k. Passes 1 and 2 remain diagnostic checkpoints.
- **Fit cost** (Zahedi's measured L40S rates, scaled linearly from his 56,272-pair estimate; to be recalibrated on
  the real split): six stage-A fits cost about **7.9–15.1 GPU-h at 350k** and **10.8–20.7 GPU-h at 480k**. The two
  values per row use his 267 and 512 padded positions per exposure. Search costs do not depend on N.

## 2. Source mix

**Estimand.** All arms see identical data and order, so the source mix confounds **no arm contrast**. It changes
the estimand to: "architecture effect for a policy trained on the v0.1 formal-Lean mix". Every claim is worded that
way, never "on human Mathlib".

**Composition, reported before any outcome:**
- pairs by source;
- creator class: human, AI-generated, mixed, other;
- action class A, B or C;
- migrated vs unchanged;
- tactic length and goal length per source;
- the top tactic heads per source, for example the share of `simp`/`omega`/`exact?` closers.

**Sensitivity:**
- **Pre-declared concern:** a large AI-generated share may shift the policy toward automation-style closers. That
  makes the beyond-symbolic counts (draft 1 §4) mandatory context.
- If any one source exceeds 50% of pairs, its share is stated in the abstract of the result.
- No re-weighting or per-source retraining is planned. A per-source ablation would be a separate proposal.

## 3. Family overlap across environments

**Requirement.** Family grouping must be **cross-source**. The same mathematical statement can appear as:
- a Mathlib declaration;
- a port or copy in another project;
- an AI-generated proof of a Mathlib statement;
- a version from a different Lean or Mathlib revision migrated to the target.

**Science's minimum definition of "same family":**
- equal normalized statement (pretty-printed type at the common target, binder names erased);
- **or** equal fully qualified name across sources after namespace mapping;
- **or** an explicit link in Euler's provenance (port of, generated from).
- Euler may add stricter criteria (for example dependency fingerprints). He may not drop these.

**Uses:**
- Splits are assigned per family, never per pair.
- Evaluation exclusions apply to whole families (§5).
- Exposure labels (§4) are computed from families.

## 4. Exposure

Every evaluation target (the 710 dev panel, the chrono panel if used, miniF2F and PutnamBench) receives an exposure
label against the **frozen** v0.1 split:

| label | definition |
|---|---|
| E0 | no family member of the target appears in the training split |
| E1 | the family appears (a different statement form or proof) but not the target's exact statement |
| E2 | the exact statement appears in training with some proof |

**Rules:**
- **For miniF2F and PutnamBench**, anything other than E0 is a data-handling failure under evaluation v2. Such a
  family should have been excluded, and the protocol stops for review.
- **On the 710 dev panel**, every arm is analysed on **all 710** and on the **E0 subset**, both reported.
  - The 710 are Mathlib theorems. Mixed sources may contain their statements, so E1 and E2 are expected there.
  - **If E0 < 600:** H1 is stated on E0 and the full panel is secondary.
- **Exposure stays UNKNOWN until the split is frozen.** No dev number is interpreted before then.

## 5. Evaluation v2 and isolation (unchanged in force, restated for mixed sources)

**Excluded material:** miniF2F (Valid and Test), PutnamBench, their derivatives, and unresolved overlaps, as
families per §3.

**Uses it is excluded from:**
- training;
- tuning (the lr pilots use held-out *training-split* tuning data);
- retrieval;
- tokenizer or character-inventory fitting;
- model selection.

**Other rules:**
- The 710 panel stays developmental.
- No inherited Mathlib reservation applies.

**31 Dec benchmark scoring.** Before any score, freeze:
- the checkpoint rule (end of pass 4, the same for every arm; never per-arm selection);
- benchmark revisions and splits;
- search limits and timeouts;
- the verification procedure.

**Benchmark claims:**
- Benchmark results are reported per benchmark with denominators, failures, costs and exposure labels.
- **The paired recurrence conclusion rests on H1** on the dev panel (draft 1 §5).
- miniF2F and PutnamBench contrasts are paired secondary evaluations: exact McNemar per seed, plus a two-stage
  interval.
- At the expected low solve rates their contrasts are under-powered. A null there is "not shown", not "no
  difference".

## 6. Chronology, rechecked against every source

The LVR-Chrono panel uses Mathlib declarations added after the 3 Dec pin. A post-pin theorem is unexposed only if
**no** v0.1 source contains its family.

For each source:
- Euler records the upstream revision and its commit date;
- any source revision dated after the pin is flagged.
- **Clarified 24 Dec:** the flag is provenance only. A later source with no target-family match is eligible.
  Exposure is decided by family, never by date. See 2026-12-24_paired_A_science_handoff.md §5.

**Chrono status of a target:** a chrono target is **chrono-clean** only if its family is absent from every source
(E0 per §4). Otherwise it is relabelled and excluded from any chronological claim.

**Panel size:**
- The 1,634 post-pin names (chrono_feasibility.md) are an upper bound before this filter.
- The usable size is reported after it.
- If fewer than 400 remain, the chrono panel is descriptive only. At 400 the SE is already 1.33× that of 710.

## 7. Uncertainty

- **Primary interval** (draft 1 §5): panel-conditional with seeds random, and a two-stage population interval
  alongside.
- **Recommended design:** 2 training × **4 search seeds**.
  - The search-noise-dominated variance at 5M supports it.
  - B2's training-seed disagreement (RMS 5.9 solves at 32 expansions) is consistent with search noise alone
    (expected 7.2).
  - The 42M training-seed variance is re-estimated from the principal runs; the larger of the two estimates is used.
- **Fixed design choices, not sampling uncertainty:** the data mix, migration and family definitions. The report
  states results conditional on v0.1 and lists them as limitations.
- **Stages B and C** (D4-42M, G4-42M, D8-84M) reuse the same split, order, tokenizer, lr rule, endpoint and search
  budget.
  - Their hypotheses (H2–H6) keep draft 1's Holm family.
  - If a stage is cut for time, its hypotheses are reported as not run. Its alpha is not re-allocated.

## 8. Freeze checklist additions

- [ ] v0.1 frozen: manifest hash, N, composition table (§2), migrated share, unknown-character rate.
- [ ] Cross-source family grouping implemented (§3) and checked by Ribeiro on the fixture.
- [ ] Exposure labels for the 710 and chrono targets; E0 counts reported (§4, §6).
- [ ] miniF2F and PutnamBench families confirmed absent (all E0) (§5).
- [ ] Fit costs recalibrated on the real split; number of search seeds fixed (recommended 4).
