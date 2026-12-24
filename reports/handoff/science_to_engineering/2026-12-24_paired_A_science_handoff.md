# Science → Zahedi: 24 December handoff for paired Programme A (written 2026-12-23 22:55)

**Basis:** director note 1868508 (replay scope for paired A).
- **Inputs, existing reports only:**
  - Ribeiro's independent comparison (proto-lean-corpus 9756633) and its closure (d0e4cce);
  - Euler's report (920930d);
  - Zahedi's 24 Dec hardware note (PAIRED_A.md at 5ed02134);
  - Science's earlier notes 2026-12-23_action_evidence_and_paired_A.md and
    2026-12-23_reduction_handover_semantics.md;
  - the B2 Phase I results on the same 710-problem panel (reports/science_v2/B2_phaseI_results.json).
- The Swart compute pause for Programme C stands. Nothing was run, scored or authorized for this note.

## 1. What the four replay draws establish, and what they do not

**Established: replay agreement.** Zahedi's reference, Euler's fresh replay and Ribeiro's independent readback agree
on all four draws:
- **200** module decisions, including **97** skips (55 no binding, 39 no simple block, 3 trace errors), all reproduced;
- 746 matched blocks (1,174 occurrences), **1,172** distinct matched literal pairs;
- 0 missing, extra, changed or reordered records;
- the compiler identity was resolved (Euler 920930d: the runtime field hashes the release archive, and the
  executable matches the reference inventory).

**Held:** all **22** expression differences (40 occurrences) remain held and are not counted.

**Conditional:** the parent bindings were *supplied* (5,546 bindings in 1,654 declaration groups), not re-extracted.
The agreement is conditional on them.

**Not established.** Each item below is UNVERIFIED wherever the comparison lacked the field:

| field | status for the 1,172 pairs |
|---|---|
| action class A / B / C (Science note §2) | **unverified**: not a comparison field |
| family grouping and the evaluation v2 family exclusions (miniF2F, PutnamBench) | **unverified** |
| split membership / training eligibility | **unverified**: 0 training grants assigned |
| rights and provenance beyond the receipts | **unverified** |
| upstream parent extraction and full source reconstruction | **unverified** (2 of 103 prefixes reproduced the full source hash) |

**Consequences:**
- The 1,172 pairs are replay evidence, **not** a training split and not a sample of one.
- The synthetic reader tests (Zahedi's 26 targeted tests, test_split_reader.py) test the consumer contract and must
  be kept separate from this replay evidence. Neither confers eligibility, and neither substitutes for the other.
- **Exposure stays UNKNOWN** for every Programme A arm until it is checked against the frozen eligible split. The
  710 problems remain development data under evaluation v2.

## 2. Conditional hardware recommendation (the split is not yet available)

Science **agrees with Zahedi's recommendation**:
- three L40S cards on Zahedi as the UZH-only route;
- one fit per card per paired seed;
- the same pinned eligible split and order for D8-42M, R-LN-42M and R-LN-21M;
- straight-line recipe including verified nonterminal actions, with closer-only only as a labelled diagnostic.

There is no dependence on Euler GPU or Swart's B2 allocation, and no go for principal execution until gates 1–3 in
PAIRED_A.md pass.

**Conditions** (Zahedi's planning estimates only):

| case | six fits | searches, 2 seeds (12) | searches, 4 seeds (24) | wall on 3 cards (fits + search) |
|---|---:|---:|---:|---:|
| 56,272 pairs (current diagnostic upper bound) | 1.27–2.43 GPU-h | 24 GPU-h, 192 CPU-h | 48 GPU-h, 384 CPU-h | about 9 h (2 seeds), about 17 h (4 seeds) |
| a larger split (fit cost about linear in pairs × passes; search unchanged) | ×N/56k | 24 | 48 | search-dominated unless N ≫ 56k |

**Recommendation as a rule** (so it does not wait for the split):
- If the frozen split arrives with enough wall time for **four search seeds + 24 h of recovery and analysis** before
  the 31 Dec 23:55 guard, run four. That requires a launch by about 29 Dec at 3 cards, and it assumes the search
  allowance of 2 GPU-h per search holds.
- Otherwise run two, and state the limits in §3 in the protocol before outcomes.
- The search CPU allowance (192 or 384 CPU-h) exceeds the remaining preparation capacity, as Zahedi notes. That,
  not GPU, is the binding constraint and needs explicit authorization.
- The KV-cached decoder (Science, reports/science_v2/kv_decode_validation.md: identical search trees on CPU, 25–39×
  less search time) is **not credited**. Its GPU bf16 parity is unverified, and it may only be used if every arm uses
  it.

## 3. What can be inferred at two versus four search seeds

> **Correction (24 Dec, about 01:20).** The first version of this section said that B2's seed disagreement showed
> training-seed variance dominates and that a third training seed was worth more than search seeds 3–4. That was
> wrong.
> - B2's per-training-seed deltas disagree by RMS 5.9 solves (6 contrasts).
> - With search SD 5.1 per run at 32 expansions and **zero** training-seed variance, the expected spread is about
>   7.2 solves.
> - So the B2 disagreement is fully explained by search noise. It is not evidence of training-seed variance.
> - Science's own power analysis (protocol_prereg_draft.md §5) stands: at 5M, search noise (SD 3.6 at budget 8)
>   dominates training-seed noise (SD 1.6).

**What search seeds reduce.** Search seeds reduce the **search-sampling** variance of each checkpoint's solve count.
That is the dominant component at 5M.

**Two vs four search seeds** (protocol draft §5, budget 8, two training seeds per arm):

| design | panel-conditional SE of a contrast | non-inferiority power at margin 5, true Δ = 0 (panel) | superiority power at true +8 |
|---|---:|---:|---:|
| 2 training × 2 search | 3.0 | 0.66 | 0.84 |
| 2 training × 4 search | 2.4 | 0.80 | 0.90 |

- **At two search seeds:**
  - one can estimate each contrast and its panel-conditional interval;
  - an "inconclusive" H1 is the *expected* outcome even when the arms are truly equal;
  - differences of a few solves are not resolvable.
- **At four search seeds:**
  - the design almost matches 4 training × 2 search seeds (SE 2.1), for the price of 12 more searches rather than
    6 more fits;
  - H1 non-inferiority power reaches about 0.8 on the panel.
- **Neither design:**
  - covers theorem sampling, which needs the two-stage interval (population power stays about 0.44 at margin 5);
  - supports scale claims (84M, H6);
  - supports extrapolation to an independent confirmation set.
- The 42M training-seed variance is unknown. The protocol re-estimates it from the principal runs and uses the larger
  of the 5M and 42M estimates.
- Exposure must be checked against the frozen split before any number is interpreted.

**Science's view:** 4 search seeds, as in protocol draft §5. If wall time forces two, state the reduced power
before outcomes.

## 4. For the 24 December decision

1. Hardware: as Zahedi recommends (UZH-only, three L40S), conditional on gates 1–3.
2. Inputs: none frozen. Waiting on Euler's eligible export and Ribeiro's comparison on action class, family, exclusion
   and split fields.
3. Science checks before freeze, unchanged:
   - the A/B/C labelling;
   - exposure against the frozen split;
   - the development-only status of the 710;
   - the paired estimand;
   - the stratum sizes for a closer-only fallback.
4. No new runs, scoring or authorization follow from this note.

## 5. Chronology for multi-source v0.1: four things to keep apart (added 2026-12-24 01:55, director note 450965d)

| concept | what it is | what it decides |
|---|---|---|
| **compiler target** | Lean v4.37.0-rc2 and Mathlib 0c200c9b, the environment every row must verify in | eligibility by verification only. It says nothing about dates or exposure |
| **source date** | the commit date of the upstream revision a row came from | **provenance only**. It is neither necessary nor sufficient for exposure |
| **family exposure** | whether a row's family (cross-source definition, draft 2 §3) matches an evaluation target's family: the 710, chrono candidates, miniF2F, PutnamBench | exclusion (miniF2F and PutnamBench) and the E0/E1/E2 target labels |
| **chronological claim** | "the policy solves theorems that did not exist when its training data was fixed" | allowed only for targets introduced after the 3 Dec boundary **and** E0 against the frozen split, whatever the source dates |

**Why source date is not the test:**
- A *later* external source with unrelated content does not threaten any chronological claim.
- An *earlier-dated* source can contain a chrono target's statement, for example a project lemma later upstreamed
  into Mathlib. A date filter would miss it.
- Only the family check protects the claim.

**Expected handling:**

| case | Science's expected handling |
|---|---|
| (a) later external source, verifies on the target, **no family match** with any evaluation target | **eligible**, if every other check passes. Record `source_after_pin` as provenance. Nothing chronological is at stake |
| (b) later (or any-dated) **copy of an evaluation target**: miniF2F or PutnamBench family | **excluded** (evaluation v2), whatever the date |
| (b) copy of a **chrono-candidate** family | **held pending, out of v0.1**: this keeps the chronological panel possible. The supply cost is at most a few thousand pairs against 350k. If Euler and Zahedi prefer to keep such rows, the target leaves the chrono panel instead. Either is valid, but it must be decided before freeze, not afterwards |
| (b) copy of a **710 dev** family | **kept**. The target is labelled E1 or E2. The 710 are development data and are analysed on all 710 and on E0 (draft 2 §4) |
| unresolved family or date | **pending**, out of v0.1 (unchanged rule) |

**Zahedi's live rejection of the fixture's post-pin control:**
- **For the v1 human-Mathlib contract it is correct.** Every v1 row comes from Mathlib at the pin, so
  `at-or-before-pin` is true by construction, and anything else signals an error. No disagreement.
- **For the versioned multi-source contract, Science recommends replacing the single `chrono` gate with two
  fields:**
  - `source_date_status`: provenance, no gate;
  - `target_family_match`: none, dev, chrono or benchmark. The gate is benchmark → reject, chrono → pending,
    dev → keep with a label.
- **If engineering prefers to keep a date-based rejection for simplicity,** Science accepts it as *conservative for
  validity*, with two conditions:
  - it is reported as a supply loss, with its count;
  - it is **not** described as the chronology guarantee. The family check must still run on earlier-dated rows.
- **This is the one point to settle** with Euler and Zahedi before live use. Existing exclusions are preserved, and
  unresolved cases stay pending.

**Chrono feasibility** (before cross-source checks, existing reports only):

| candidate set | count | what it is |
|---|---:|---|
| Zahedi's stable-window leads | **520** | parsed signatures, pin to 8 Dec, no toolchain or lock change: the better first source |
| name additions | 1,634 | pin to 22 Dec master, regex on names; a wider, noisier upper bound |

- Neither is a usable count yet. The usable panel is what remains E0 against the frozen v0.1 split (case (b) above).
- A non-descriptive chrono analysis needs ≥ 400 targets. From the 520 leads, that tolerates losing about 120 to
  exposure or verification. If more are lost, the chrono panel is descriptive only, and the 1,634 set needs the same
  stable-environment parsing first.
- The 710 stay development-only, with E0/E1/E2 unknown until freeze. miniF2F and PutnamBench stay isolated,
  including derivatives and unresolved plausible overlaps. No legacy Mathlib reservation is reinstated.

## 6. Multi-goal states: a reversible encoding (added 2026-12-24 04:56, director note ec628c1)

**Replies to:** Euler (proto-lean-corpus acef3b2 / aaea3de) and Zahedi (de8ef6b).

**The problem.** All 305 multi-goal occurrences hit the double-LF hold. None of the 3,111 single-goal occurrences
did. The cause is that a flat string cannot carry goal boundaries:
- under a "\n\n" join, a single goal containing a blank line and two goals are **the same string**;
- the same holds for a "\n" join (invented examples E3 and E4 below collide under both).

Science agrees with Zahedi: **never split flattened text**. The boundaries must come from the source, as the REPL
or trace's ordered goal list, and travel explicitly.

### 6a. Storage framing (export; the reader's view)

- **New fields for the multi-source (v2) schema:**
  - `goals`: JSON array of strings, ordered as Lean reports them (main goal first), each goal verbatim;
  - `goal_count`: an integer equal to len(goals);
  - `goal_utf8_bytes`: an integer array, the UTF-8 byte length of each goal.
- **Duplicate integrity checks:** the count and the lengths duplicate what the JSON array already encodes. They
  exist so that a truncated, re-serialised or hand-edited row fails loudly.
- **No text normalisation:**
  - no Unicode normalisation (NFC or NFD);
  - no whitespace changes inside goals;
  - no reordering;
  - blank lines inside a goal are preserved as data.
- **Validity: hold the row, never repair it**, if any of these fail:
  - goal_count ≥ 1 and equal to len(goals);
  - every goal non-empty;
  - every goal is valid UTF-8 with no lone surrogates. JSON `\ud800` alone is invalid.
  - goal_utf8_bytes[i] equals the byte length of goals[i];
  - no NUL characters.
- **Identity:**
  - v2 pair ID = SHA-256 of compact ASCII-escaped JSON `[goals, tactic]`, with goals as an array.
  - This deliberately differs from the v1 ID `[goal, tactic]`, so the two schemas can never collide silently.
  - Single-goal rows also carry their `v1_id` for cross-reference.
- **v1 is preserved unchanged:** the readers, fixtures and holds for historical inputs stay as they are.

### 6b. Model input (Zahedi's encoder; a separate decision from storage)

- **Science's choice:** one new **reserved control token GSEP** between consecutive goals. It is not a character:
  `goal_1 GSEP goal_2 … SEP tactic EOS`.
- **Why a control token:**
  - it is the only flat model input that is unambiguous: E3 and E4 give different inputs;
  - it never collides with goal text;
  - it costs one embedding row (+640 or +896 parameters, i.e. about 0.002–0.003% of a 21–42M arm).
- **Rules:**
  - single-goal rows contain no GSEP and are byte-identical in content to v1's encoding;
  - the same encoder must be used at **search time**: the harness passes the REPL's goal list, never a pre-joined
    string. Every arm uses the same encoder, so no arm contrast is affected.
- **Not chosen:** "\n" or "\n\n" joins. Both are lossy (E3 equals E4). C0 and B2 comparability is no longer
  required under evaluation v2, which was the only reason to keep them.

**Tokenizer and padding effects:**
- **Character inventory:** unchanged in kind. GSEP is a control, outside the ≥ 20-occurrence character fit. The fit
  runs over the goal and tactic characters only, so admitting multi-goal rows can only add counts.
- **Truncation:** the last 1,200 goal characters, extended to "the last 1,200 goal positions", where GSEP counts as
  one position.
  - Report how many rows lose whole leading goals versus part of one.
  - The main goal is first, so left-truncation can cut the main goal of a long multi-goal state. Report that count
    separately.
- **Padding:** multi-goal rows were about 8.9% of the diagnostic occurrences (305 of 3,416) and are longer than
  average, with (count − 1) GSEPs per row. Zahedi's scenarios of 267 and 512 positions per exposure were measured on
  a population that excluded them, so expect a modest increase. **Re-measure on the real split** rather than adjust.

### 6c. Invented round-trip examples

All are synthetic; byte counts are UTF-8.

| | goals | chars | bytes | round trip | collides under "\n\n" or "\n" join? |
|---|---|---|---|---|---|
| E1 | `["x : ℕ\n⊢ x + 0 = x"]` | 17 | 21 | exact | n/a |
| E2 | `["case inl\nh : p\n⊢ p ∨ q", "case inr\nh : q\n⊢ p ∨ q"]` | 22, 22 | 26, 26 | exact | no |
| E3 | `["h : a = b\n\n⊢ b = a"]`, one goal with an embedded blank line | 18 | 20 | exact | **yes, with E4** |
| E4 | `["h : a = b", "⊢ b = a"]` | 9, 7 | 9, 9 | exact | **yes, with E3** |
| E5 | `["f : ℝ → ℝ\n⊢ ∀ ε > 0, ∃ δ > 0, \|x\| < δ → \|f x\| < ε"]` | 49 | 67 | exact | n/a |

**Invalid rows** (the fixture must stop on each):
- goal_count 2 with one goal;
- goal_utf8_bytes [20] for E5;
- `[""]`;
- `[]`;
- a lone surrogate;
- a trailing empty goal `["a", ""]`.

**Fixture:** Zahedi's proposed generator covers these. Ribeiro checks it independently before any reader revision.
This review can proceed in parallel with checks on unaffected (single-goal) rows.

## 7. Director response to Euler's pilot request (ec628c1): Science's position

- **Now:** there are zero eligible rows. The 3,145 pairs within the reader limits are diagnostic.
  - Nothing to propose.
  - The fallback is the shortfall report and the private review package. Whole-proof passes do not substitute for
    verified actions.
- **If a smaller eligible split emerges:**
  - **Shape:** a feasibility pilot keeps D8-42M versus R-LN-21M, 2 training × 4 search seeds at 8 expansions, dev
    only, with exposure reported. It is never pooled with full A, and no checkpoint is selected from it.
  - **Below about 50k eligible pairs**, Science's view is that it supports **only a pipeline check**, not an
    architecture inference. 21–42M models are in a data-limited regime there, where an arm contrast measures
    regularisation (as in the closer-only analysis, §3 of the 23 Dec action-evidence note).
  - **Cost** (director's scaling): four fits ≈ (0.80–1.52) × N / 56,272 GPU-h, plus an uncalibrated 32 GPU-h and
    256 CPU-h for 16 searches.
  - Reprice on actual padding and search rates before proposing anything to Sirawit.

## 8. Common endpoint and vocabulary accounting (added 2026-12-24 13:55, director note 3361dde)

Documentation only, from existing reports. B2's frozen endpoint is preserved. There is no per-arm checkpoint
selection and no tuning on the 710.

### 8a. Is the pass-4 common endpoint still appropriate?

**What B2 shows and does not show.** B2's two D8-42M bases had a dev NLL per character of:

| seed | at 20k steps | at 30k steps |
|---|---:|---:|
| 1 | 0.6009 | 0.6238 |
| 2 | 0.6053 | 0.6341 |

- Both were trained with the fixed C0 recipe: 504,596 historical pairs, **with-replacement sampling**, lr 6e-4 with
  no pilot, about 3.8 passes.
- **What it shows:** a 42M dense model *can* pass its held-out NLL optimum within about 4 passes on a corpus of this
  size.
- **What it does not show:**
  - the optimal pass count for v0.1 (different data, shuffled passes, a tuned lr);
  - anything about Lean solves. NLL and solves are only moderately rank-correlated (C_design B0: Spearman
    0.57–0.79).

**Science's position: keep the pass-4 common endpoint as the primary.**
- **A fixed, pre-declared, common exposure is what makes the comparison paired.** Choosing the endpoint per arm, or
  after seeing curves, would be selection.
- **The estimand must be worded accordingly:** "architecture effect at equal training exposure (four passes of
  v0.1)", not "at each arm's best training length".
- **The risk is differential over-training.**
  - D8-42M has twice the unique parameters of R-LN-21M and may overfit earlier.
  - R-LN's stochastic depth is also a regulariser.
  - So pass 4 can favour the recurrent arm for a reason other than its recurrence. This is confound 2 of draft 1,
    sharpened by B2. The report must state it.

**Cheap safeguards** (no new tuning, no 710 use):
1. Record the **held-out tuning NLL** (training-split tuning data, as for the lr pilots) for every arm at passes 1,
   2, 3 and 4. The checkpoints at passes 1 and 2 already exist in the protocol; add the NLL at pass 3, without
   saving that checkpoint.
2. **Pre-declared over-training flag** for an arm: its tuning NLL at pass 4 exceeds its minimum over passes 1–4 by
   more than 0.01 nats per character, in either seed. The flag is reported next to every contrast that involves
   that arm.
3. **Search at pass 2 stays diagnostic.** If budget allows, it runs with the *same* budget and seeds for every arm,
   is pre-declared as diagnostic, and never replaces the primary.

**How to read a reversal between a diagnostic checkpoint (pass 1 or 2) and the primary (pass 4):**

| pattern | statement |
|---|---|
| same sign at pass 2 and pass 4 | the contrast is robust to endpoint, within these two exposures |
| sign changes, **and** the arm that loses ground at pass 4 is over-training-flagged | "endpoint-dependent: at equal four-pass exposure X ≥ Y, but Y led at two passes and over-trained by pass 4". This is attributed to differential over-training, **not** to architecture capability at optimal training length |
| sign changes, no flag | "endpoint-dependent without a training-loss explanation". Reported as unresolved; the primary verdict stands, with that caveat |

- **In every case the primary H1 verdict is the pass-4 one, as pre-registered.** A reversal never triggers
  re-selection.
- The remedy, if needed, is a separately proposed run at a different common endpoint for all arms.

### 8b. Vocabulary accounting for the proposed ordered reader

| component | count |
|---|---|
| characters | those with ≥ 20 occurrences in the v0.1 **training split** goals and tactics (fitted once, frozen with the manifest) |
| **controls: 5** | PAD, SEP (goal → tactic), EOS, UNK (as in the historical trainer: PAD, SEP, EOS, UNK = 0..3), **plus GSEP** (goal → goal, §6b) |
| V | n_chars + **5** |

**Corrections to earlier wording:**
- Draft 2's "plus 4 controls" is corrected to **5** for the ordered reader.
- Draft 1's historical 433 + 4 vocabulary stays with the historical models only. It is never merged or reused for
  v0.1.
- There is no BOS.

**Parameters and padding:**
- **Embeddings are tied** (head = embedding), so GSEP adds **d parameters** per arm: +640 (D8-42M, R-LN-21M) or
  +896.
- **Padding:** GSEP adds (goal_count − 1) positions per multi-goal row. Actual parameter counts and padding are
  **conditional on the eligible split**, and are recomputed from it before freeze.

**Training and search serialization must be byte-identical:**
- one encoder function maps an ordered goal list and a tactic to
  `[c(g1) … GSEP c(g2) …] SEP [c(tactic)] EOS`;
- the goal part is left-truncated to the last 1,200 positions, with GSEP counted;
- unknown characters map to UNK.
- The search harness passes the REPL's ordered goal list to the **same** function, never a pre-joined string.
- A single-goal row produces no GSEP.
- **Parity test before freeze:** for a fixture of synthetic rows (§6c, E1–E5), the training encoder and the search
  encoder produce identical id sequences.
