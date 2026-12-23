# B2 Phase I preregistration: controlled objective comparison (FROZEN 2026-12-23 01:56)

Frozen before any Phase I fine-tune. It follows reports/science_v2/B2_plan.md §3, and the deviations are listed in §7.
Data: reports/science_v2/B2_collection.md.
Scripts:
- `scripts/b2_extract.py` and `scripts/b2_phase1_files.py` (data);
- `scripts/b2_finetune.py` (training);
- `scripts/m4_search.py` (evaluation).

## 1. Common training recipe (every arm)

- **Initialization:** C0 D4 checkpoints `sv2c0_D4_lr0.001_s1` and `_s2`, the training seeds 1 and 2. The seed
  also sets data order.
- **Steps and batch:** 3,000 optimizer steps, batch 64 LM examples, warmup 100, the same schedule as the base
  trainer (`b2_finetune.py`).
- **lr grid:** {1e-4, 3e-4}, symmetric for every arm.
- **Loss:** sequence-mean NLL on the tactic; the goal cap is 1,200 characters, as in the base.
- **Mix:** non-A arms replace **25%** of each LM batch with their arm data (`frac` 0.25); the other 75% is human
  pairs.
- **Auxiliary heads:** λ 0.1, auxiliary batch 64, on top of the full human batch.

## 2. Arms

| arm | arm data (25% of batch, unless noted) | primary control |
|---|---|---|
| **A** | none (100% human) | A0 (base, no extra steps), reported only |
| **A+x** | `axh`: human tactics at the same collected states as B (2,379 rows over 2,351 states) | A |
| **B-samp** | `pos` (3,329 states, ≤ 8 positives), one positive drawn uniformly per visit, NLL | A+x |
| **B-set** | the same `pos`, set-valued likelihood −log Σ_{t∈P(s)} p(t\|s) | B-samp |
| **C** | `ei`: shortest verified proof per theorem (3,297 steps) | A+x |
| **C-nosym** | `ei_nosym`: ei restricted to theorems the symbolic control does not solve (1,738 steps) | A+x, and reported vs C |
| **D-traj** | A + value head, target d_traj (`val`, 29,832 rows) | A |
| **D-min** | A + value head, target d_min | A |
| **E** | A + applicability head (`app`, 450,256 rows) | A |

- **Arm F** (a combination) is defined only after G1, in a separate amendment, from arms that pass.
- **Search is unchanged in every arm;** the heads are training signals only.

## 3. lr selection, made before the main evaluation and blind to dev

- Every (arm, seed, lr) checkpoint is searched once on `sel_panel`: 200 train-split theorems from 195 files
  outside every collection pool, seed 7.
- Search: S3, k 8, **8 expansions**, sample seed 51, harness v2 prefix states, the same flags as the evaluation.
- **Rule:** per arm, take the lr with the larger solve total summed over both seeds. Ties go to 3e-4.
- The same lr is used for both seeds.
- The dev panel is not used for selection.

## 4. Evaluation (primary)

- **Panel:** dev, the 710 theorems `p2_dev800.jsonl`, harness v2 prefix states.
- **Search:** S3, k 8, reexpand 2.0, tactic timeout 10 s, full-file verification.
  - **32 expansions** is the matched primary budget; 8 and 16 are reported as anytime counts from the same run.
  - Clock 600 s, non-binding; the clock-cut fraction is reported.
- **Seeds:** sample seeds 11 and 12, the same as A0 in P0, so all arms pair with A0 per theorem and seed.
- **Goal format:** search keeps its historical blank-line join (`goal_sep` default), identical to A0 and P0.
  - This keeps comparability with the A0 baseline.
  - The training-format mismatch affects all arms equally, except that the B, C and E arm data are now
    single-newline. That is a known, symmetric-in-evaluation limitation, reported.
- **Measures:**
  - verified solves;
  - solves beyond the symbolic union (dev portfolio + grind ∪ A0 proofs), as gained and displaced counts;
  - Lean calls, expansions and wall time;
  - REPL `Unknown proof state.` events per run (harness-fault rate).

## 5. Gate G1 (per arm vs its primary control; paired by theorem and search seed)

- **Δ:** the mean paired difference in solves at 32 expansions, averaged over the 2 training seeds × 2 search seeds.
- **Promote:** Δ ≥ +4 **and** Δ beyond symbolic ≥ +2, **and** Δ > 0 in both training seeds (averaged over search
  seeds).
- **Futility:** Δ ≤ 0, or Δ beyond symbolic ≤ 0 with the gain coming only from symbolic-solvable theorems
  (automation selection).
- **Otherwise unresolved:** replicated only if cheap (B2 plan §4).
- **Uncertainty:** a two-stage bootstrap (theorems; then training seeds), 2,000 resamples. The 90% interval is
  reported for every Δ.
- With 2 training seeds this is a screening gate, not confirmation (seeded SD about 3.6 at 32 expansions).
- Every arm is also reported vs A and A0, with both seeds shown. Negative and futile results are kept.

## 6. Budget, ordering and stops

| item | estimate | basis |
|---|---:|---|
| fine-tunes: 9 arms × 2 seeds × 2 lr | 36 × 0.14 = **5.0 GPU-h** | C0 D4: 30,000 steps in 4,844 s |
| lr selection: 36 × 200 theorems at 8 expansions | **≈ 1.0 GPU-h** | P0 throughput |
| main evaluation: 9 arms × 2 seeds × 2 search seeds at 32 expansions | 36 × 0.35 = **12.6 GPU-h** | P0: 4 runs in about 3.6 GPU-h with collection pilots |
| **Phase I total, excluding collection** | **≈ 18.6 GPU-h** | Phase I cap 32, minus collection 4.45 = 27.5 available |

- **Order:** all fine-tunes, then selection, then the main evaluation, arm by arm (A and A+x first).
- Each stage runs under its own gpucoord ticket, with an aborting chain if outputs are missing.
- **Hard stop:** cumulative B2 ≥ 8.35 + 24 = 32.35 GPU-h stops Phase I and reports what is complete.
- **Futility stop:** none mid-way. All arms run, because they share controls.

## 7. Deviations from the B2 plan (stated before running)

1. **C-nosym:** the plan was "remove single-tactic proofs and top up with human pairs". Here: ei restricted to
   theorems the symbolic control does not solve, at the same 25% batch fraction.
   - Exposure is matched; the unique set is smaller (1,738 steps), so it is repeated more.
   - Removing symbolic-solvable *theorems* is a stricter and cleaner cut than removing single-tactic proofs.
2. **lr selection:** the plan said "chosen on dev per arm". It is now done on a separate train-split panel (§3),
   so that dev solves are not selection-biased.
3. **Mix fraction** fixed at 0.25 for every arm-data source. It was unspecified in the plan.

## Amendment 1 (2026-12-23 06:25), before any dev evaluation outcome (selection on the train panel only)

**Why:** the §6 evaluation estimate was wrong. P0 wave 3 ran two 710-theorem evaluations concurrently (64 shards) in
78 min of ticket time, i.e. **0.65 GPU-h per evaluation**, not 0.35. I had halved a shared figure twice.
- At that rate 36 evaluations cost about 23.4 GPU-h.
- Phase I has used 4.45 + 0.07 + 4.16 GPU-h, plus about 1 for selection.
- So the §6 hard stop (B2 cumulative 32.35) would be hit after roughly 28 evaluations.

**Changes:**
1. **Concurrency:** 3 evaluations at a time, 27 shards each (81 search processes, about 38 GiB at about 470 MiB
   each), instead of 2 × 32.
   - Outcomes do not depend on sharding: the per-theorem sample seed and the non-binding 600 s clock make them
     shard-independent.
   - Heavier load can raise tactic timeouts (10 s wall). All Phase I arms, **including A**, run under the same
     concurrency, so arm-vs-arm comparisons (G1) are unaffected. Comparisons to A0 (run at 64 processes) are
     reported with timeout counts and flagged.
2. **Hard stop:** set to the B2 plan's own Phase I cap. P0 (3.90) + Phase I ≤ 32 gives **B2 cumulative
   35.90 GPU-h**, instead of 32.35.
3. **Order:** arm by arm, both training seeds × both search seeds, in this order:
   A, A+x, B-samp, B-set, C, C-nosym, E, D-traj, D-min.
   - If the stop is reached, the arms not completed are reported as not evaluated.
   - G1 is applied only to complete arms.

Nothing else changes.

## Amendment 2 (2026-12-23 06:27): lr-selection panel (before any dev outcome)

- **Problem:** the first selection launch (sel_panel: 200 theorems in 195 files) was stopped after about 4 minutes,
  costing 0.06 GPU-h.
  - Per-file setup (prefix environment and full-file verification) took about 90% of the time: about 47 theorems
    per minute against a mean search time of 4.9 s, which would allow about 590 per minute.
  - Projected about 2.6 h, past the 2 h ticket.
- **Change:** `sel_panel2`, 200 train-split theorems as 10 random theorems from each of 20 random files with ≥ 10
  theorems, from files outside every collection pool (seed 7).
  - Everything else in §3 is unchanged: 8 expansions, sample seed 51, the same rule and ties.
  - The partial results of the first launch (all from checkpoint A s1) are discarded unread for selection.
- **Trade-off:** 20 files cover less of Mathlib than 195. For a two-way lr choice under a shared rule, this is
  acceptable. The panel's coverage is reported.

### Amendment 1, operational note (2026-12-23 07:55)

- In the first evaluation ticket, 81 processes at about 550–670 MiB each overfilled the 44.5 GiB GPU, and 6 shards
  died of OOM.
- Later tickets use **20 shards per evaluation** (60 processes).
- Dead shards are re-run whole with identical arguments (`scripts/b2_eval_r.sh`). Seeded per theorem, so the
  results equal an uninterrupted run. Partial outputs are kept aside, not merged.
- Shard count does not affect outcomes (amendment 1). No dev outcome has been analysed.
