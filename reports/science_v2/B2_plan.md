# Science v2 · Phase B2: training objectives, verified learning and data efficiency (research plan)

**Status:** plan v1, published 22 Dec 2026. It is a plan, not a preregistration. Each stage below gets its own frozen
preregistration in git before any of its runs.

**Authority:** director intervention of 22 Dec 2026, relayed by the owner in session:
- cumulative ceiling **120 GPU-h** (prep 8, controlled 32, replication 24, scaling 40, contingency 16);
- the reservation is extended to **31 Dec 2026**. This is confirmed by the owner's message. No machine-level record
  was found, so the actual expiry is re-checked at each check-in.

**Archived, with results and conclusions kept:** C0, depth extrapolation, normalization (R-LN) and the portfolio
studies.

**Long-term goal served:** a competitive, open-weight, roughly 1B-parameter Lean prover trained from random
initialization. B2 should tell D2 which training signal to pay for.

**Hard limits:**
- dev data only (the 710 searchable dev theorems, harness v2; train-split theorems for collection);
- miniF2F-test, the Mathlib locked test and the Track C reserves stay closed;
- no production 126M or 1B training, no external paid services, no public release.

## 0. What prior evidence already says (so B2 does not repeat it)

| prior result | implication for B2 |
|---|---|
| **P2** (harness v1, locked test): 2 EI rounds gave +auto 182 vs control 149. The mechanism was mostly *learning when to call automation*. On dev, EI was not better than v1 (21 vs 21) | arm C must separate automation selection from genuinely new coverage. Collection must use harness v2 (P2 used v1, which missed same-file declarations) |
| **Track D E46/E58:** replacing 4 labels per batch with verified retrieval-derived alternatives improved 8-slot success in 8/8 cells (+9 to +22 of 1,024 sites). Gains beyond the 242-site symbolic union: 0, +1, +1, −1 | more positive labels raise "proposes an accepted action" but not coverage beyond symbolic. Arm B must test the *objective* (set-valued vs sampled) on identical labels, and report beyond-symbolic coverage |
| **Track D E13b:** verified oversampling ≈ human action-length control | additional exposure is a serious confound. Every arm needs an exposure-matched control |
| **Track D E20/E23:** formal pretraining and 4× exposure raised applicability. Strict proofs moved less | applicability and NLL are diagnostics only (also C_design B0: Spearman(NLL, solves) 0.57–0.79; EI breaks it) |
| **v2-C2 / v2-D2b / stage 2:** verified self-training works from a competent start and reinforces unfaithful procedures from a weak one | EI at 5M is on the edge of competence. Report its collection yield honestly; a low yield is itself a result |
| **Today's portfolio audit:** a second D8 seed added 24 proofs, the same checkpoint only 16. The "repeat" search seed did **not** seed sampling | **search seeding must be fixed and verified before any B2 evaluation** (§2) |

## 1. Reference setting

- **Body:** C0 D4 (5.07M dense char encoder–decoder; lr 1e-3; 30k steps × bs 64 on the 504,596 human pairs).
  - It is the C0 dense reference at the target size, with 2 seeds already trained and S3 dev results on record.
  - D8 (10M) is the Phase II second size.
- **Phase I protocol:** every arm starts from the same D4 checkpoint (seeds 1 and 2) and gets **the same number of
  extra optimizer steps, the same batch size and the same lr grid**, as P2's step-matched control did.
  - A from-scratch variant is tested in Phase II only for objectives that survive (§5). Fine-tuning effects need not
    equal from-scratch effects.
- **Evaluation (dev, 710 theorems, harness v2):**
  - search: S3 re-expandable best-first, k = 8, **32 expansions per theorem as the matched budget**;
  - the clock is raised so it does not bind (target ≤ 5% clock-cut, set in P0), so evaluations can share the GPU
    without changing outcomes;
  - Lean calls, expansions and wall time are logged and reported;
  - **2 independently seeded search repeats** per checkpoint.
- **Symbolic control:**
  - the root portfolio (rfl, simp, aesop, omega, linarith, norm_num, decide, ring, exact?, tauto, positivity,
    simp_all, trivial, assumption, exact le_rfl) plus grind, run on CPU with no model;
  - a stronger union: the symbolic portfolio ∪ the D4 control's proofs.
  - Every arm reports **solves** and **solves beyond the symbolic union**, as gained and displaced counts.
- **Statistics:** paired comparisons on theorem IDs, a bootstrap over theorems (all runs of a theorem move together),
  both training seeds shown, run-to-run SD reported. NLL, applicability and action validity are diagnostics only.

## 2. Stage P0: preparation and pilots (≤ 8 GPU-h)

**P0.1 Seeded search (CPU + ≈ 0.3 GPU-h).**
- Add a sampling seed: torch generator seeded from (search seed, theorem key).
- Verify: the same seed reproduces candidate sets; different seeds change ≥ 50% of sampled candidate sets at the
  root on a 50-theorem probe.
- No change to search semantics otherwise.

**P0.2 Evaluation protocol (≈ 2.5 GPU-h).**
- D4 seeds 1 and 2 × 2 search seeds, at 32 expansions with a raised clock, 2 searches sharing the GPU.
- Measures:
  - clock-cut fraction;
  - run-to-run SD;
  - correspondence with the C0 S3 numbers at the 120 s clock;
  - throughput (theorems per GPU-h when sharing).
- These runs are also the Phase I baseline A0 (the base checkpoints, without extra steps).

**P0.3 Symbolic control (CPU only).** The portfolio + grind on all 710 dev theorems; the union with A0.

**P0.4 Collection pilot (≈ 2 GPU-h).**
- D4 seed 1, S3 search on **500 random train-split theorems** (seed 0, disjoint from dev by split), 2 search seeds.
- Logged per tree: failures, the full tree, and all alternative closers at the closing node (collection mode only;
  at most k−1 extra Lean calls per closing node).
- Yield measures:
  - verified proofs per GPU-h, and their split into single symbolic tactic vs other;
  - states with ≥ 2 distinct verified positives;
  - applicability labels;
  - distance labels (demonstrated length vs the minimum found over trees).

**Gate G0 (end of P0), on measured numbers:**

| check | condition | if it fails |
|---|---|---|
| evaluation | clock-cut ≤ 5% at the chosen clock, seeds verified, both baselines complete | fix or stop |
| collection | projected to give, within ≤ 10 GPU-h of pool search, ≥ 1,000 verified non-trivial train proofs (not one portfolio tactic) and ≥ 500 states with ≥ 2 distinct positives | the affected arms (B and/or C) are cut, and the plan is revised in git |

## 3. Phase I: controlled objective comparison (≤ 32 GPU-h)

**Collection:** one D4 collection run on N train theorems (N from P0.4, ≤ 10 GPU-h) × 2 search seeds. It supplies
B, C, D and E from the **same** data, so arms differ by objective and label use, not by acquisition.

| arm | objective | controls the confound of |
|---|---|---|
| **A** | continued human imitation (step-matched) | baseline |
| **A+x** | human imitation, with the same number of extra *examples* drawn by repeating human pairs of the collected states | exposure / extra examples |
| **B-samp** | imitation where each collected state's label is sampled uniformly from its verified positive set, mixed with human data at a fixed fraction | label information (vs A+x) |
| **B-set** | the same states and positives, **set-valued likelihood** −log Σ_{t∈P(s)} p(t\|s) | objective only (vs B-samp) |
| **C** | verified EI: collected proofs (shortest per theorem) + human data, P2 mix | verified self-data |
| **C-nosym** | C minus proofs that are a single portfolio/grind tactic, topped up with human pairs to equal size | automation selection vs genuine coverage |
| **D-traj** | A + auxiliary head predicting remaining length along the demonstrated (human/found) trajectory | value from trajectory length |
| **D-min** | A + auxiliary head predicting the minimum remaining distance over all found trees (an upper bound on the true minimum; truncated labels flagged) | true distance vs trajectory length |
| **E** | A + auxiliary head predicting whether a sampled tactic applies (Lean-labelled successes and failures from collection) | applicability |
| **F** | combination of arms that pass G1 | interaction |

**Design rules:**
- Every arm uses the same steps, batch, lr grid (2 values, chosen on dev per arm, symmetric), seeds 1 and 2, and
  evaluation protocol.
- Auxiliary heads are small (one linear or MLP head on the encoder's pooled state) and add < 1% of parameters. They
  are used only as training signals; search is unchanged.
- **D as a search value** (re-ranking the frontier) changes inference. It is a secondary probe, run only if D passes
  G1 as a training signal.

**Gate G1 (per arm, vs its control, preregistered in the Phase I prereg):**

| outcome | condition |
|---|---|
| **promote** | mean paired Δ solves ≥ +4 at 32 expansions and Δ beyond-symbolic ≥ +2, positive in both training seeds |
| **futility** | mean Δ ≤ 0, or beyond-symbolic Δ ≤ 0 with solves only from automation selection |
| otherwise | unresolved; replicated only if cheap |

**Phase I costs (estimates, re-checked after P0):**

| item | GPU-h |
|---|---|
| collection | ≤ 10 |
| fine-tunes: about 10 arms × 2 seeds × 2 lrs × ≈ 0.15 | ≈ 6 |
| evaluation: 10 × 2 seeds × 2 search seeds × ≈ 0.35 (shared GPU) | ≈ 14 |
| **total** | **≈ 30, cap 32** |

## 4. Replication (≤ 24 GPU-h)

- Promoted arms plus A get a third training seed and fresh search seeds.
- C (EI) gets a second collection round only if round 1 passes G1, with matched collection cost reported.
- **Gate G2:** the promoted effect keeps its sign in the third seed and holds the threshold in the pooled mean.

## 5. Phase II: scale relevance (≤ 40 GPU-h; only for arms passing G2)

- Sizes: 5M (D4), 10M (D8) and one ~35M model if measured throughput allows. One recipe per size, a symmetric lr
  grid of 2.
- **From-scratch training** with the winning objective vs A, at 2 unique-data budgets (U/2, U) and matched exposure.
- Questions:
  - does the advantage persist or shrink with size?
  - does extra unique data, repeated exposure, EI or the auxiliary signal give the best return per training and per
    inference GPU-h?
- No Cartesian sweep: at most about 8 training runs plus evaluation.
- **Gate G3:** the effect at the largest size keeps its sign with a lower 90% bound > −2. Otherwise it is reported as
  not scale-robust.

## 6. Phase III: engineering handoff

A recipe recommendation for D2 in reports/handoff/science_to_engineering/, coordinated through GitHub with zahedi and
ribeiro (their branches and machines untouched). It covers:
- implementation requirements;
- data flow (collection, verification, formal-only provenance);
- failure modes;
- measured costs per verified proof and per training token;
- uncertainty.

## 7. Accounting, stopping and reporting

- **Ledger:** reports/science_v2/B2_ledger.tsv. One row per GPU ticket and per CPU job (gpucoord usage plus
  /usr/bin/time), with a cumulative total against 120 GPU-h. Every stage records its estimate vs actual.
- **Stops:**
  - futility per arm (G1);
  - stop the programme early if every arm is futile, and write a synthesis plus the next direction;
  - any STOP or PAUSE note, or the reservation's expiry;
  - no spending to exhaust the budget.
- **Reports:** STATUS + commit + push + email at each stage, plus hourly heartbeats. Disagreements go to
  notes_from_science.

## Initial decision gates (summary)

| gate | when | passes if | if it fails |
|---|---|---|---|
| G0 | end of P0 (≤ 8 GPU-h) | seeded evaluation works with clock-cut ≤ 5%; collection projected ≥ 1,000 non-trivial proofs and ≥ 500 multi-positive states within ≤ 10 GPU-h | cut B and/or C, revise in git |
| G1 | each Phase I arm | Δ ≥ +4 solves and ≥ +2 beyond symbolic, both seeds | futility, drop |
| G2 | replication | sign kept in seed 3, pooled mean ≥ threshold | not promoted to Phase II |
| G3 | Phase II | largest size keeps the sign, lower 90% bound > −2 | "not scale-robust" |
