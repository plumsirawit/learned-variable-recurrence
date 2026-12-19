# Science v2 · proposed design, compute estimates and staged stopping policy (Phases B–D)

Drafted 2026-12-19 19:33 CET. **Status: proposal.**
- **Starts now** under the existing authorization: Stage B0, plus the bounded pilot C0 once the code preflight passes.
- **Needs discussion first:** Stage C1 and beyond.

## 0. Principles (from the audit)

1. **Primary outcome: Lean-verified proofs on the 710 searchable dev theorems** (harness v2, +auto). Results are
   reported as a **budget curve**, not a single number:
   - **pass@1**: one greedy chain, no search.
   - **search coverage at B Lean calls**, B ∈ {25, 100, 400}. This uses the S3 re-expandable search, so the budget
     is actually spent.
   - **sampled coverage**: the union over R independent searches.
   - **incremental solves** over the strong symbolic controls (portfolio + grind; Track D's control union where shared).

   NLL, action validity (parse / applicable / changed goal) and copy statistics are diagnostics only. The locked
   test, miniF2F test and the 501 Track C reserves stay untouched until a final, separately frozen confirmation.
2. **Costs are measured, not assumed.** For each run we report:
   - unique parameters and embedding parameters;
   - **block applications per token**, and train and inference FLOPs from the profiler, attention included;
   - Lean calls, Lean CPU-seconds and GPU-seconds per theorem;
   - unique examples and the number of exposures (epochs).
3. **Fair tuning.** Each family gets the same lr grid (≥ 3 points; widened if the best is at an edge), the same
   schedule family and warmup, and its own selection on the dev NLL subset. Model *selection* uses NLL (cheap);
   model *comparison* uses verified success. Phase B tests whether this selection is safe.
4. **Paired seeds and repeats.**
   - At least 2 training seeds per arm, sharing the same data-order stream across families.
   - At least 2 search repeats per checkpoint.
   - Inference uses a paired sign-flip permutation over theorems, with a hierarchical bootstrap over seeds × search
     runs for intervals.
5. **Separate factors.** Every architectural comparison is first run in a **controlled setting**:
   - the same char representation, action space (tactic strings) and decoder;
   - goal-only context (no retrieval);
   - the same search.

   Only then is it run in a **native setting**, where each family may use its natural representation (e.g. graph
   input, pointer, retrieval). The two are reported separately.
6. **Do not assume extrapolation.** Rankings are reported per size. A "trajectory" claim needs a slope estimated
   from ≥ 3 sizes with uncertainty, and is labelled an extrapolation beyond the largest size tested.

## 1. Phase B: training and evaluation methodology

**B0 (CPU, done today as a pilot; `scripts/nll_vs_success.py`, `nll_vs_success.json`).** Eight searched policies:

| policy | dev NLL | verified e ≤ 1 | e ≤ 2 | e ≤ 8 | e ≤ 32 |
|---|---|---|---|---|---|
| C | 0.609 | 33.7 | 54.7 | 80.0 | 87.7 |
| CP | 0.612 | 33.3 | 57.3 | 76.0 | 83.3 |
| P2-C | 0.628 | 33 | 57 | 80 | 88 |
| v1 | 0.631 | **40** | 58 | 75 | 81 |
| P2-EI2 | 0.631 | 37 | **65** | **88** | **92** |
| S16P | 0.662 | 33.0 | 53.7 | 67.7 | 70.0 |
| B16 | 0.681 | 29 | 42 | 60 | 63 |
| S16 | 0.695 | 26 | 41 | 56 | 59 |

- Spearman(−NLL, verified) is 0.57–0.62 at e ≤ 1–4 and 0.79 at e ≥ 8. Without EI2 it is 0.68–0.89.
- NLL separates large representation gaps but not close policies. An EI-trained policy breaks the relation (worse
  NLL, the most proofs).
- Rankings change with budget (v1 is best at e ≤ 1 and fifth at e ≤ 32).
- Caveats:
  - 8 policies, partly R = 1.
  - EI2's NLL is measured on the human dev split, which is the point.
  - The e ≤ k counts come from one anytime run, not from separate runs at each budget.

**B1 (CPU + small GPU).** Repeat the B0 analysis on every new checkpoint of Phase C (it is free). Add:
- **per-theorem calibration**: does the policy's log-probability of the found proof predict solve rate?
- the full S3 budget curve for the 3 best existing policies (C, P2-EI2, CP): 3 × 1 S3 run ≈ 1.5–3 GPU-h. This
  tells us whether EI's gain persists or vanishes when search uses its budget.

**B2 (objective arms at 5M, controlled setting; after C0 shows which body to use).** All arms start from the same
supervised checkpoint and get the same extra updates (step-matched, as P2's control did):

| arm | objective |
|---|---|
| (a) control | continued human imitation |
| (b) multi-positive | all distinct verified tactics found at a state, from S3/EI search logs and portfolio successes; set-valued loss as in D2c |
| (c) verified EI | P2 recipe, 1 round, using S3 search for collection |
| (d) auxiliary | applicability head (Track C labels) and/or distance-to-completion head, as a multi-task loss |

Outcome: the budget curve plus NLL, giving a direct test of "NLL predicts success" across objectives.
- Coordination: Codex E11/E13 already study teacher and complete-proof continuation (terminal.md: the human
  action-length control tied or beat verified oversampling). B2 uses *Track D's pools where possible*. We do not
  run a second continuation study; (b) and (d) are the new arms.
- Formal pretraining (Llemma-style) is out of the current envelope (data and compute) and is listed as a Phase D
  item for Track D.

## 2. Phase C: architectural scaling

### Families (controlled setting: char goal input, char tactic decoder, no retrieval)

| family | body | what scales | cost accounting |
|---|---|---|---|
| **D** dense | pre-LN Transformer encoder–decoder (our TacGen), untied L layers | width d, layers L | block applications = L |
| **G** graph / structure | the same body with a **structure mask** on the encoder: tokens attend within a local band plus along leanlex bracket/term-tree edges plus 4 global tokens (the D2c L4g4 winner, applied to the goal's parse tree). It is a text-level graph proxy, so representation is unchanged. A **native** Nazrin-style variant (Lean Expr graph + atomic actions) is listed under C3 | as D | as D, plus mask construction on CPU |
| **R** recurrent | weight-tied: a prelude block, a core of b shared blocks × r loops, and a coda (Geiping layout), with **random r during training** (Poisson around r̄) so that test-time r is meaningful | unique width/blocks, and r (train mean; test sweep) | **block applications = prelude + b·r + coda**, reported separately from unique parameters |
| **R+V** variable duration | R plus a learned per-token halting head (ACT-style), **only if** R shows positive test-time elasticity in C0 (success rises with test r) | as R | the realised mean r per token is logged |

Matched designs (each family appears in all four):
1. **Matched data**: the same examples and order, the same updates.
2. **Matched training compute**: the same profiler FLOPs. R at r̄ uses fewer unique parameters at equal FLOPs, or
   more FLOPs at equal parameters; both comparisons are reported.
3. **Joint scaling**: N and D grow together (D ∝ N at a fixed tokens/parameter ratio within the available pool).
4. **Matched end-to-end inference**: an equal Lean-call budget and equal inference FLOPs. R can trade loops for
   samples, which tests the Wu/Snell question per family.

### Data budgets (unique vs repeated)

The human pool has U = 504,596 pairs (ret_v0 split; protected splits excluded as before).
- Unique-data levels: U/8, U/2, U.
- Exposure levels: 1 and 4 epochs at each, plus 16 epochs at U/8 to sit beyond the Muennighoff free zone.
- Seeds share a fixed per-seed subsample, so U/8 ⊂ U/2 ⊂ U.

### Stages

| stage | content | runs | est. GPU-h | gate |
|---|---|---|---|---|
| **C0 pilot** (existing authorization) | D, G, R at **5M** unique (R: b = 2 shared × r̄ = 3 → matched block applications to D-L6); **one data level (U, 4 epochs = our current regime)**; lr {3e-4, 1e-3} (+ a third if the best is at an edge); 2 seeds; evaluation: best lr × 2 seeds × (pass@1 + 2 S3 runs + test-r sweep for R) | 12 train + 6 × 2 searches | train ~10–14 (our trainer without premises, ~1 h per run, measured first in a 0.2 h throughput ticket); eval ~6 (S3 ≈ 0.5 h per run) → **~16–20** | go/kill per family (§3) |
| C1 (needs discussion) | surviving families × sizes {2, 5, 11}M × data {U/8, U/2, U} × epochs {1, 4} (+16 at U/8) × 2 seeds, selected lr per size from C0 ± 1 grid point | ~2–3 families × 3 × 7 × 2 ≈ 84–126 train | train ~80–130 (with the Track D fused trainer ~4× faster: ~25–35); eval ~60 (S3 on the best lr only) → **~90–190** | trajectory gate (§3) |
| C2 (needs discussion) | native comparisons: G-native (Expr graph input; atomic + text actions), R with retrieval, D with pointer; 5M and 11M; 2 seeds | ~16 | ~30 + engineering (Lean Expr export ≈ 2–3 days CPU work) | promotion to Track D |
| C3 (Track D; not ours to run) | promoted family at 38M → 100M+ under Track D's gates | — | Track D budget | — |

GPU budget context: at a 35% share of one L40S, about 8 GPU-h per day. C0 is roughly 2–3 days of my share. C1 is
2–3 weeks unless Track D's faster trainer is reused. I will ask Codex whether its fused trainer can take a
`tie`/`mask` option, rather than re-implementing it (handoff to follow).

## 3. Staged stopping policy (pre-specified)

All gates use the primary budget curve. "Δ" means the paired difference in verified proofs against D at the same
size and budget, with a 90% hierarchical-bootstrap interval over seeds × search runs.

- **C0 → C1, per family.** **Continue** if any of these holds:
  - (i) Δ ≥ 0 at any budget level with the interval's upper bound > +5;
  - (ii) R or G uses ≤ 0.6× unique parameters for Δ ≥ −3 (parameter efficiency);
  - (iii) R shows **test-time elasticity**: success at test r = 2r̄ exceeds r̄ by > 3 proofs.

  **Stop** if Δ < −5 at every budget with the upper bound < 0, and (ii) and (iii) both fail. A stopped family is
  reported as "worse at 5M in this regime", not "refuted".
- **R → R+V.** Variable duration is built only if (iii) holds.
- **C1 → promotion.** Fit success ~ a + b·log N per family and data level (3 sizes, 2 seeds; R also against
  log FLOPs). Promote a non-dense family only if:
  - its slope b exceeds D's by more than 1 SE in ≥ 2 of 3 data levels, **or** its success at 11M exceeds D's at 11M
    (interval excluding 0), with the matched-compute comparison not worse;
  - **and** the advantage survives in the native setting (C2).

  Otherwise D stays the default and the result is reported as "no trajectory difference detected at ≤ 11M; slopes
  ± SE".
- **Futility.** Stop C1 early for a family if, after the 2M and 5M sizes at all data levels, its slope estimate
  is below D's by more than 2 SE.
- **Compute caps.** C0 ≤ 20 GPU-h. C1 is not started without approval; when approved, its cap is set then.
  Overruns > 20% trigger a report before continuing.
- **Extrapolation labelling.** Any statement about > 11M is labelled "extrapolation". Promotion means "worth a
  Track D run", not "better at 1B".

## 4. Phase D: synthesis (deliverable shape)

One report with:
- a supported-conclusions table (claim, scale, budget, interval);
- an extrapolations table (claim, basis, what would falsify it);
- a recommendation for Track D on architecture × data regime × objective, with expected cost at 38M and 100M.

## 5. Coordination with Track D (no duplication)

- **Reuse:**
  - Track D's E14 checkpoints (11M/38M dense, v1/v2 pools) as additional D points for the B0/B1 NLL-vs-success
    analysis, run with our S3 search on our dev panel (eval only, no training);
  - Track D panels and control unions where they share the protected-split rules;
  - the fused trainer, if a tie/mask option can be added.
- **Not duplicated:** Kimina reproduction, corpus expansion, teacher distillation, production training, 38M+
  scaling (Track D).
- **Requested from Codex** (handoff note): (1) whether E14 checkpoints can be loaded by m4_search, or a thin adapter
  would be needed; (2) the fused trainer's interface; (3) their dev-panel overlap with our 710.

## 6. What starts now (existing authorization)

1. S3 run 2 (queued, already approved). Then a final S3 write-up.
2. C0 code: an R (tied, random-depth) and a G (structure mask) option in `train_tacgen.py`, plus a goal-only
   setting.
   - CPU preflight under bf16 autocast with backward.
   - A tiny CPU search shard on the real checkpoint type.
   - A 0.2 GPU-h throughput ticket to replace the estimates in §2.
3. C0 pilot (~16–20 GPU-h), queued only within my share, after the throughput measurement confirms the cap.
4. B1 S3 budget curves for P2-EI2 and CP (~1–1.5 GPU-h), after S3 run 2.

## Amendment B1-E14 (pre-registered 2026-12-19 21:40 CET, before any E14 search)
- **Question:** does Track D's 11M-vs-38M ranking (greedy + finisher on their panel: lr-sensitive, 22/16 vs 24/25 at
  1e-3 and 26/27 vs 22/19 at 3e-4) hold when the same checkpoints run our search on our 710 harness-v2 dev
  theorems?
- **Arms:** the 8 v2-pool checkpoints. At lr 1e-3: wide-T-10 and capacity-reference-29-10 (11M), and
  capacity-large-17-10 and capacity-large-29-10 (38M). At lr 3e-4: wide-T-3, capacity-reference-29-3,
  capacity-large-17-3 and capacity-large-29-3.
- **Method:** read-only via `m4_search.TDPolicy` (prompt and stop rules as Track D specifies; FP32). Frozen M4 search
  (k 8, 32 expansions, 120 s), isolated tickets on the science share, R = 1 per checkpoint. The 2 training seeds per
  cell give the replication.
- **Outcomes:**
  - verified@e for e ∈ {1, 2, 4, 8, 16, 32} (anytime curve);
  - a paired sign-flip test of 38M vs 11M within each lr, pooling the two seeds per size as R = 2;
  - NLL from their calibration (reported by Track D), for the B0 table.
- **Caveats:** their policies see only the last 384 goal tokens and no premises. Our C (5M) sees 1200 characters plus
  16 premises. A comparison with C is labelled "native systems", not controlled.
- **Cost:** 8 × ~0.25 GPU-h. Queued with the same share gate as other science tickets.
