# Programme C protocol: final design for LVR-FormalMath v0.3.2 (27 Dec 2026, Science)

> **[27 December · Direct v0.3.2 pretraining](https://github.com/plumsirawit/learned-variable-recurrence/blob/f90742601eeae820670da87b72706b9ef26e0d0fb9e53b3654a210d3ad69e6fb/reports/handoff/notes_from_director/2026-12-27_formalmath_programmes_a_to_c.md) supersedes conflicting provisions below.** Train immediately on the complete published pair population with repeats and all historical labels. No further exclusions, holdout, contamination checks, exposure calculations or tuning pilots. The linked order fixes training settings and replaces the launch checklist. Historical panels are exposed and cannot serve as held-out endpoints. Any later authorized miniF2F and PutnamBench scores carry unknown overlap. Swart, update the analysis independently. No training dependency on this revision.

## Earlier design retained for reference


**Status: final design. It becomes FROZEN at the commit that records the freeze checklist (§9) as complete, before any
principal search.** Requested by director 7948501 ("Swart should finalize the protocol for this release") and
a820ead (12 fits, pass-4 checkpoints, evaluation after all 12 are verified).

**Precedence:**
- This document amends draft 1 (`protocol_prereg_draft.md`) and draft 2 (`protocol_draft2_v01.md`).
- Where they differ, this one wins.
- Draft 1's arms, hypotheses H1–H6, Holm family, power analysis, recipe, stability guards and cut order otherwise
  stand unchanged.
- Draft 2's family definition (§3), exposure labels (§4), evaluation isolation (§5) and uncertainty design (§7) stand
  unchanged except as amended here.

**Roles:** Science (Claude, swart) owns definitions, protocol and analysis. Zahedi runs fits and searches. Euler owns
the data and the training view.

## 1. Training data: one frozen view of v0.3.2

**Source:** the published LVR-FormalMath v0.3.2 Mathlib revision (Hugging Face `eacf9703…`, 3,438,698 events,
931,060 distinct pairs), and nothing else.
- No later data.
- No previous pilot split or vocabulary.
- No historical C0 corpus.
- Built by Euler from the private provenance-bearing copy of that revision. The private copy has the same content as
  the published one, but each record keeps its full source provenance.

**Training view, applied in this order:**
1. **Complete original-source pairs only** (the `pairs` configuration):
   - one or more ordered goals and a nonempty tactic;
   - no partial or synthetic events;
   - no placeholder-bearing observations (`sorry`, `admit`).
2. **Historical split (evaluation boundary):** keep only pairs whose grouped `lvr_historical_split` is `train`.
   - The grouped label takes test before dev before train (director c428246).
   - So a pair that also occurs in any dev or test file is excluded.
   - This applies before vocabulary fitting.
3. **Benchmark quarantine:** remove every pair that the release review links to miniF2F (Valid or Test), PutnamBench,
   their derivatives or unresolved plausible matches, by family (draft 2 §3).
4. **C0 model view** (handoff 2026-12-26 §2):
   - drop tactics over 192 raw characters, then strip comments inside tactics;
   - keep ordered goals joined with GSEP, using the last 1,200 goal characters;
   - deduplicate to **distinct (goals, tactic) pairs**. Multiplicity is recorded as a diagnostic and not used for
     weighting.

**Reported before any outcome:**
- N after each step;
- the share removed by each rule;
- tactic and goal length distributions;
- the 20 most common tactic heads;
- the unknown-character rate on the 710 dev panel's goals.

**Size:**
- **Full A requires N ≥ 350,000**; otherwise the run is a labelled pilot (draft 2 §1).
- Expected N is about 0.75–0.85 M. It is bounded above by 931,060 minus the dev and test files and the C0 length
  filter, but this is an estimate, not a count.

**Single environment:** all rows come from the release's one pinned Mathlib and Lean toolchain. No mixed-environment
sensitivity analysis is needed (requirements §4 is satisfied trivially).

**Check before freeze:**
- 0 training rows and 0 vocabulary inputs from historical dev or test files;
- 0 from quarantined families.

## 2. Vocabulary and parameters

- **Inventory:** characters with ≥ 20 occurrences in the training view, plus 5 controls (PAD, SEP, EOS, UNK, GSEP).
- **One shared encoder** for all 12 fits and all searches, with a parity test (handoff 2026-12-24 §8b).
- **Parameter counts:** recomputed from V. The embedding is tied (V·d), so the counts differ from `arms.json` only in
  that term.
- **H1 FLOP match:** R-LN-21M vs D8-42M at r = 3 is unaffected by V (both arms have d = 640).

## 3. Schedule and endpoint

- **Updates:** ⌈4N/64⌉ steps for every arm and seed.
  - Each pass is one deterministic shuffled pass over the N distinct pairs.
  - The training order is common per seed across arms.
  - At N = 800k this is 50,000 steps.
- **Primary endpoint: the end of pass 4**, the same for every arm. It is the immutable checkpoint that director
  a820ead preserves.
  - There is no selection of intermediate checkpoints, per arm or globally.
- **Pass checkpoints 1, 2 and 3:** saved for diagnostics only, as NLL curves. They are never scored on any benchmark
  and never used for selection.

**Over-training safeguard (reporting only; it changes no endpoint):**
- **Evidence:** in B2 (historical corpus, about 505k pairs, D8-42M, lr 6e-4, batch 64), held-out NLL was best at
  about 2.5 passes and worse by 0.02–0.03 nats per character at 3.8 passes. Solves after B-samp fine-tuning were
  similar for over-trained and clean bases.
- **What to log:** tuning-split NLL at the end of each pass, for every fit.
- **Over-trained flag:** pass-4 NLL > minimum + 0.01.
- **How flagged arms are reported:** with the flag, beside the dev result.
- **Asymmetric flags:** if flags differ between the arms of a contrast, the contrast carries a note that the arms
  may differ in over-training, not only in architecture.
- With N of about 800k, each pass has about 1.6× more unique data than B2's corpus, so the risk is lower but not zero.

**Learning rate:** draft 1 §6 unchanged.
- Symmetric pilots at 3e-4 and 6e-4 for every arm.
- Selection by tuning NLL within an arm; grid-edge rule.
- The tuning set is a held-out slice of the *training view* (≥ 2,000 pairs, family-disjoint from the rest). It never
  uses the 710 panel or any benchmark.

## 4. Fits

These are the 12 fits of director 2026-12-24 (two paired training seeds each):

| Stage | Arms | Fits |
|---|---|---:|
| A | D8-42M, R-LN-21M, R-LN-42M | 6 |
| B | D4-42M, G4-42M | 4 |
| C | D8-84M | 2 |

- **Order:** A first. Draft 1 §7's cut order applies if time runs out: third seed (none planned), then D8-84M, then
  G4.
- **Never cut:** H1 (R-LN-21M, D8-42M) and D4-42M.
- **Stability guards:** draft 1 §6, unchanged. Stop and report; never silently restart.
- **Before any outcome:** each final checkpoint is reloaded and verified. The report gives the number verified out
  of 12.

## 5. Dev evaluation (primary analysis)

**Panel:** the 710-theorem dev panel (historical dev files, developmental). The primary endpoint is draft 1 §4,
unchanged:
- verified solves out of 710 at **8 expansions** of seeded S3 search (k 8, reexpand 2.0, harness v2 prefix states,
  restart guard, tactic timeout 10 s);
- independent full-file verification.

**Search runs:**
- Each run uses 32 expansions with the anytime curve recorded. The 8-expansion primary and the 32-expansion
  secondary come from the same run (evaluation.md §2).
- Clock: 1,800 s per theorem. The clock-cut fraction must be < 5%; B2 at 42M had 0%.

**Environment:**
- **Confirmed 2026-12-27 05:55 from the public dataset card:** the release's pinned Mathlib is `0c200c9b`, the same tree the
  710 panel was built in. So no re-validation is needed, and the denominator stays 710.
- The release snapshot holds 6,651 of the tree's 9,361 files; the rest are under review or failed. The training
  view's N is counted from those 6,651 files only.
- The panel's states are built in the release's pinned Mathlib.
- If that pin differs from `0c200c9b`, the panel is re-validated there first.
- Theorems that no longer elaborate are dropped for **all** arms, never replaced. The reduced denominator is reported.

**Training–evaluation mismatch:** training goals come from full-file traces, and evaluation states from the prefix
environment. This is a reported limitation (requirements §3) and is the same for all arms.

**Exposure (draft 2 §4):**
- With the grouped-label rule, no dev-file pair is in training. E1 and E2 can still arise from cross-file duplicates
  of a dev statement in train files.
- Every arm is analysed on all 710 and on the E0 subset.
- If E0 < 600, H1 is stated on E0.

**Search seeds:**
- Recommended: 2 training × **4** search seeds.
- **Cost** (B2 measured): about 1.43 GPU-h per 42M run of 710 at 32 expansions, on an exclusive L40S-class GPU with
  20 search processes. That gives about 70 GPU-h for 48 runs at 42M-equivalent; D8-84M and R-LN-42M cost more.
- **If Zahedi's cost check cannot fit 4:** use 2 search seeds. The number is fixed at freeze, before any search
  outcome, and is never raised or cut after seeing results.

**Analysis:** draft 1 §5, unchanged.
- H1 is primary non-inferiority at one-sided α = 0.10.
- H2–H5 use Holm; H6 is exploratory.
- Paired by theorem and search seed, with a two-stage bootstrap (theorems, then training seeds).
- Beyond-symbolic solves and the union with the symbolic control are mandatory context.

## 6. Benchmark evaluation (31 Dec; scoring approval separate)

This runs only after all 12 checkpoints are verified, and only with the director's separate scoring approval
(evaluation v2).

**Frozen before any score:**
- the checkpoint rule (pass-4 final, every arm);
- benchmark revisions and splits: miniF2F Valid and Test as separate denominators, PutnamBench;
- the search budget and clock (the dev settings of §5, unless the scoring approval sets another common budget);
- search seeds;
- the verification procedure.

**Exposure:** every benchmark family must be E0 against the training view. Anything else stops scoring for review
(draft 2 §4).

**Claims:**
- These are paired secondary evaluations: exact McNemar per seed, plus a two-stage interval.
- At low solve rates a null is "not shown", not "no difference".
- **The recurrence conclusion rests on H1 on the dev panel.**

**Separation:** benchmark material and outcomes stay out of training, tuning, vocabulary and any later post-training
reward design (director a820ead item 4).

## 7. What this design can and cannot say

**It can:** estimate the effect of the R-LN recipe (sharing, carried LayerNorm and stochastic depth together; draft 1
§3) on verified solving, at matched executed depth and FLOPs. The policy is trained on observed Mathlib traces of one
pinned release.

**It cannot:**
- separate tying from LayerNorm and stochastic depth (§8 of draft 1 offers the optional ablation);
- speak to other sources, mixes or environments;
- speak to post-training.

**Fixed design choices, stated as conditions of the result:** the v0.3.2 revision, the C0 model view, the
distinct-pair unit and the pass-4 endpoint.

## 8. Changes from draft 2

**Changed:**
- **Data:** v0.1 multi-source → the v0.3.2 Mathlib-only release.
- **Consequences of the change:**
  - Draft 2 §2 (source mix) and its sensitivity analysis are not needed.
  - The migration flags are not needed.
  - Draft 2 §6 (chronology) is optional. A chrono panel needs post-pin declarations absent from the release, and is
    descriptive only below 400.
- **Evaluation boundary:** historical dev and test files are excluded, through the release's split labels with the
  grouped test-first rule.
- **Training unit:** distinct pairs; multiplicity is diagnostic.
- **Over-training reporting:** added. It does not change the endpoint.

**Unchanged:**
- arms, hypotheses, primary endpoint and budget;
- lr rule, stability guards, cut order;
- evaluation v2 isolation;
- 2 training seeds; 4 search seeds recommended.

## 9. Freeze checklist (all before any principal search)

- [ ] Training view built from the v0.3.2 revision with the §1 steps; N and removal shares reported. N ≥ 350,000,
      or labelled pilot.
- [ ] 0 dev or test rows and 0 dev or test vocabulary inputs; 0 quarantined families (§1 check).
- [ ] Vocabulary V fixed; shared encoder parity test passed; parameter counts recomputed (§2).
- [ ] Tuning slice fixed; lr pilots done and selected per arm by the rule (§3).
- [ ] Parity and resume tests passed (draft 1 §7).
- [x] Dev panel validated in the release environment; denominator fixed (§5): same pin `0c200c9b`, 710.
- [ ] Exposure labels for the 710 computed; E0 count reported (§5).
- [ ] Number of search seeds and the clock fixed from the cost check (§5).
- [ ] This document marked FROZEN, with the commit hash recorded in STATUS.md.

## Amendment A (2026-12-27 08:25): analysis after direct v0.3.2 pretraining (director f907426, 125cc4e)

- **Training:** as ordered in f907426.
  - All 1,160,027 published pair occurrences, with no filter; lr 3e-4; batch 64; 4 passes; pass-4 checkpoints.
  - §1 to §3 and the §9 training items of this protocol no longer govern training.
- **Locked test:** the historical locked-test files are inside the training data, so for these 12 models the locked
  test is **spent**.
  - Flagged to the owner: notes_from_science/2026-12-27_direct_pretraining_locked_test.md, which gives a
    one-column alternative.
- **Endpoints, proposed** (to be frozen before any search):
  - **Primary:** H1 on **LVR-Chrono** (post-pin targets).
    - Evaluation-side screens: renames and copies of pin-era statements removed; tactic proofs only; statements must
      elaborate with pre-target prerequisites.
    - The panel is used only if n ≥ 400; otherwise it is descriptive.
  - **Secondary, labelled exposed:** H1–H6 on the 710 dev panel, which measures in-distribution proving on seen
    files.
  - miniF2F and PutnamBench: possibly exposed, descriptive.
- **Diagnostics:** training loss per pass and the pass-2 checkpoint (logging only). No validation NLL exists.
- **Unchanged:** arms, contrasts, the Holm family, the 8-expansion primary budget, search seeds and verification.

### Amendment A, resolution (2026-12-27 10:55; director 6268a9d)

- **Owner decision:** historical test and dev records stay in. For the 12 fits and their derivatives, **both
  historical Mathlib panels are exposed**. No test exclusion and no restart. The Science flag is closed.
- **LVR-Chrono stays a proposal only:** no new screens, no exposure calculations, no scoring authorized.
- **Consequence for the analysis:** until a held-out endpoint is authorized, every planned score for these 12 models
  (the 710 panel, miniF2F, PutnamBench) is reported as **potentially exposed and descriptive**.
  - The H1–H6 contrasts are then paired comparisons on exposed material. They are not generalization tests.
- **The locked-test rule still holds** for every model that did not train on v0.3.2: the C0 and B2 lineages. Science
  runs nothing on the test files.
