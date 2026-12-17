# P1 protocol: learned value function for best-first proof search (baseline component)

Drafted 17 Dec 2026 17:15 CET. **Status: DRAFT.** Frozen when the infrastructure (tree dumping, theorem lists)
is written and smoke-tested on train-split theorems only, before any dev or test search with a value function.

**Positioning** (`positioning.md`): value-guided proof search is established (the HTPS/Evariste critic, Lample et
al. 2022; AlphaProof 2024; Polu et al. 2022). P1 is **not a contribution claim**. It completes the v1 baseline and
measures, at our scale, how much search guidance helps step choice, which Q3 identified as the bottleneck.

## Question

At an equal search budget, does ordering best-first search by policy log-probability plus a learned value of the
goal state solve more held-out Mathlib theorems than policy log-probability alone? Atomic and +auto tracks are
reported separately.

## Data (no test-set trees)

- The existing M4 search trees are on **test** theorems and are **not used** for training.
- **Theorem lists** use the same construction as `test_theorems.jsonl`: first tactic state of each theorem/lemma.
  - `train_theorems.jsonl`: train-split files (sha1 split < 90).
  - `dev_theorems.jsonl`: dev-split files (90–94). Leakage filter against train goals, as for test (exact and
    Jaccard ≥ 0.9 flagged and excluded).
- **Tree generation:**
  - Run the frozen M4 v1 search (same policies, k 8, 32 expansions, 120 s, 10 s per tactic) on a random
    **6,000 train-split theorems** per track, seed 0.
  - Every node is dumped: goal text, depth, parent, tactic, log-prob, expanded or not.
  - Caveat: the policies were trained on these theorems' human traces, so search there is easier than on held-out
    theorems. This is the standard regime in prior work and is disclosed. Dev selection is the guard against
    over-fitting to it.
- **Labels:**
  - Nodes on a found proof path get 1.
  - Expanded nodes whose subtree contains no proof get 0. This is censored: "not proved within budget".
  - Unexpanded frontier nodes are excluded.
  - Train/val split is by theorem (95/5).

## Value model

- Same architecture family and size as the policy trunk: char-level transformer, ~5M parameters, d 320, L 4.
  Goal text in, sigmoid out.
- Trained from scratch with BCE. Class balance is reported, not resampled. 20k steps, lr from {1e-4, 3e-4}
  chosen on tree-val AUC.
- A **non-neural baseline value**, parameter-free, required by the evaluation rules:
  `−(number of goals) − 0.001·(goal length)`.

## Search variants (same search code; only the priority changes)

- **S0 (baseline):** priority = cumulative log-prob (M4 v1).
- **S-λ:** priority = cumulative log-prob + λ·log v(goal), λ ∈ {0.5, 1, 2, 4}. λ is chosen on dev.
- **S-heur:** the same form with the non-neural value (its own λ chosen on dev from the same grid).

## Budget and fairness

- **Primary:** equal wall clock (120 s per theorem) **and** equal expansions (32). Value calls are charged to the
  wall clock.
- **Secondary:** Lean tactic calls per theorem, reported.
- Search isolation rule: wall-clock searches get the GPU alone. Clock-cut audit with `exp`/`s`.
- S0 is **re-run** under the same conditions as the value variants; old M4 numbers are not reused.

## Evaluation

- **Dev:** 800 dev theorems (fixed random subset, seed 0). S0, S-heur and S-λ (all λ) per track. Choose λ*, and
  λ_heur*, by dev solved count; ties go to the smaller λ.
- **Test** (locked; read once): the 4,680 M4 test theorems with S0, S-heur(λ_heur*) and S-λ*, per track.
  File-level verification as M4.
- **Report:**
  - solved counts with Wilson 95% CIs;
  - paired McNemar S-λ* vs S0 and vs S-heur;
  - expansions, Lean calls and seconds per solved theorem;
  - the clock-cut share.
  - The atomic and +auto tracks are reported separately, never pooled.
- **Verdict:** "value helps" if S-λ* > S0 on test with McNemar p < 0.05 on that track, and S-λ* ≥ S-heur.
  Otherwise "not shown", with the effect and CI reported.

## Cost estimate

- Tree generation: 2 tracks × 6,000 theorems, 12 shards, about 5 h of GPU with search isolation.
- Value training: about 1 h.
- Dev search: 2 tracks × 6 variants × 800 theorems, about 6 h.
- Test search: 2 × 3 × 4,680, about 24 h.
- Total about 1.5 days of mostly exclusive GPU time. P2 (verified EI) is scheduled after P1's dev stage.

## Pre-freeze headroom check (17 Dec 18:30) — P1 not frozen; reordered behind P2

**Smoke tests** (train split, frozen M4 v1 settings, k 8, tree dump on):
- Atomic: 3 files, 7 theorems, 0 solved.
- +auto: 15 files, 409 theorems, 7 solved (1.7%), 6 verified. Mean 1.7 expansions per theorem, 0 clock-cut.
- Labels: 686 expanded nodes give 677 negatives and 9 positives. One of the 9 positives comes from a proof that
  failed file-level verification; labels must therefore use verified proofs only (fix before any use).
- The infrastructure works: theorem lists, the `thms` option, tree dump and label extraction.

**Why the search ends** (existing M4 v1 test results, 4,680 theorems per run, unsolved theorems only):

| Run | Solved | Frontier empty | 32 expansions | Clock 120 s | Mean expansions (unsolved) |
|---|---|---|---|---|---|
| v1_atomic_k8 | 19 | 4,612 (98.9%) | 28 | 21 | 2.5 |
| v1_auto_k8 | 150 | 4,505 (99.4%) | 10 | 15 | 2.1 |
| v1_atomic_k32 | 31 | 3,186 | 6 | 1,457 | 3.1 |
| v1_auto_k32 | 172 | 3,064 | 1 | 1,443 | 3.0 |

**What this means.**
- A value function changes only the order of the frontier. It cannot help a search whose frontier becomes empty:
  there every generated state has already been expanded.
- At k 8 the frontier is still non-empty at budget end on only 49 (atomic) and 25 (+auto) of the 4,680 test
  theorems. That is an upper bound of about 1% of theorems that ordering could even affect, before any value error.
- At k 32 the clock-cut share is about 31%, but with ~3 expansions per theorem the time goes to executing sampled
  tactics, not to choosing among states. Most clock cuts were also inflated by GPU contention (m4_results.md).
- Label sparsity confirms it: about 1 positive per 75 expanded nodes; trees have depth ≤ 4.
- So the binding constraint of v1 is **candidate generation** (the policy rarely proposes a tactic that applies and
  makes progress), not search ordering. P1 as drafted would almost surely return "not shown" for a structural
  reason we can already state.

**Decision** (optimisation order within the approved P1/P2 programme; not a scope change):
1. P2 (verified expert iteration) goes first: it trains the policy on its own verified proofs and targets the
   binding constraint.
2. P1 is kept as a draft and revisited on the post-EI policy. Before freezing, the same headroom check is rerun;
   P1 is run only if the non-empty-frontier share at budget end is at least 10% of theorems.
3. This check is recorded as a result in its own right: on this testbed, a learned value for best-first ordering
   (the HTPS/AlphaProof component) has at most ~1% headroom at k 8.
