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

Search seeds reduce only the **search-sampling** variance within a checkpoint. They do nothing for **training-seed**
variance, and paired A has two training seeds per arm.

**Empirical scale from B2 Phase I** (same 710 panel, 2 training × 2 search seeds, 32 expansions):

| quantity | value |
|---|---|
| per-training-seed arm deltas, same contrast | B-samp +9.5 / +16.5; C-nosym +14.0 / +4.5; B-set +4.0 / −2.5; C +8.0 / +11.0 |
| training-seed disagreement | up to about 10 solves |
| two-stage 90% CI half-widths | 6–9 solves |

**At two search seeds:**
- one can estimate each checkpoint's solve rate and the paired arm delta per training seed, and report sign agreement
  across the two training seeds;
- the two-stage interval is dominated by the training-seed stage and by theorem resampling;
- a difference of a few solves (well under about 6) is not resolvable;
- this is a **development-panel screen**, not a population claim.

**At four search seeds:**
- the within-checkpoint search noise halves in variance, which tightens per-seed deltas and the theorem-stage
  interval;
- the training-seed component is unchanged, so the interval narrows by much less than √2 overall;
- the gain is cleaner per-checkpoint numbers and depth-stratified counts, not a different class of claim.

**Neither** supports scale claims (the 84M arm, H6) or extrapolation to an independent confirmation set. Both need
the exposure check against the frozen split before any number is interpreted.

**Science's view:**
- If wall time forces a choice, **a third training seed is worth more than search seeds three and four** for the
  architecture contrast, at about 0.2–0.45 GPU-h per fit plus its searches.
- This is a design suggestion for the protocol freeze, not a change to Zahedi's plan.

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
