# Ribeiro pilot V: offline value function for best-first search (spec, design frozen)

**Design frozen 2026-12-29 22:32 CET · Science (swart).** Director note `188cee1c` (owner decision), with addendum `ee5e3b17`. Executed by LVR Ribeiro.

**Status:** nothing runs yet. Runner code and commit are named in Amendment 1, before any search. The same bundle request as pilot N applies (`ribeiro_pilotN_search_tricks_spec.md` §8). Any change after this commit is a dated amendment.

## 1. Question

Does a value head V(s), trained only on training-split search traces and added to the node priority, raise verified solves of the frozen Programme C search at a fixed budget?

**Design source:**
- the C2 draft's arm V (`followup_C2_rlvr_system3_prereg_draft.md` §4.4; Prover-Euler's `pe_c2/value_head.py`): a calibrated "proved within budget" head with priority cum_logprob + λ·log p;
- NanoProof's critic predicts negative remaining depth inside AlphaProof-style MCTS, and reports no value ablation.

**Target choice:** the binary target below, not remaining depth. At 8 expansions most searches never close, so depth labels would exist only on the rare solved trees. The binary label also uses the failed ones.

## 2. Parents, environment

**Parents:** D8-42M s1 and R-LN-21M s1 (pass-4, staged on ribeiro). Their trunks stay **frozen**, so the policy is unchanged and only a head is trained.

**Trace searches:**
- **Environment:** the training pin (Lean v4.37.0-rc2, Mathlib `0c200c9`, REPL `7cd717a`; present on ribeiro).
- **Harness:** the bundle `TheoremSearch` with C1's settings: S3, 8 expansions, k = 8, temperature 1, cap 192, 10 s / 1,800 s, decoder K.

**Scoring:** miniF2F Valid environment (Lean 4.24.0, Mathlib `f897ebcf`; built on ribeiro).

## 3. Data (training split only)

**Targets:** the 512 names of `c1_target_pool.jsonl` (sha256 `c50d5ed28d62ccb9…`; v0.3.2 training split; disjoint from miniF2F, PutnamBench and the dev panel by source; outside the C2 pool by C2's rule).
- Split, seeded and file-disjoint: `ribeiro_pilotV_split.json` (seed 20261230; 412 **trace** targets, 100 **λ-slice** targets; 462 files).

**Trace searches:** each parent searches every trace target once, seed 301 (824 searches).
- The trace wrapper (as in `pe_search.py --trace`, pure observation) records every REPL transition for **all** searches, solved or not: state, tactic, status, next state.

**Label:** for every state s created in a trace search, y(s) = 1 iff the search's transition graph contains a path from s to a closing transition ("s was proved within the search"), else 0. The root's label equals the search outcome.

**Input:** the state's goal list, encoded exactly as the policy encodes it (the same 1,200-character window and separator).

**Held-out calibration slice:** 10% of trace targets (seeded by file, seed 7). They are used for early stopping and calibration only.

## 4. Value head

**Architecture:** `ValueHead` from `pe_c2/value_head.py`. It applies LayerNorm and a linear layer to the mean-pooled final hidden states over the goal tokens + SEP of the frozen parent.
- One head per parent, d = the parent's width.
- Trained with BCE, AdamW lr 1e-3, batch 256.
- At most 5 epochs, stopping at the best calibration-slice log-loss.
- Class weights are not used.

**Reported:** label base rate, calibration log-loss, Brier score, ECE (10 bins), and AUC.

**Gate V0:** if the calibration-slice AUC is ≤ 0.6 for a parent, its head is not used in search. That parent's V cells are reported as "head not informative" and are not run.

## 5. Use in search and λ selection

**Priority:** a new node's best-first key becomes cum_logprob + λ · log max(p(s), 1e-4), where p(s) = sigmoid(head(s)).
- p is computed once per created state.
- The root is unchanged, and the reexpand penalty is unchanged.
- At λ = 0 the hooked search must reproduce S3 exactly (fixture test, §7).

**λ selection**, on the 100-target λ-slice only (training pin, seed 302, before any miniF2F pilot score):
- Run λ ∈ {0, 0.5, 1, 2} per parent (800 searches).
- λ* per parent is the value with the most verified solves; ties go to the smaller λ.
- If λ* = 0 for a parent, that parent's V cell on Valid is not run. It is reported as "no λ > 0 helped on the training slice".

## 6. Evaluation and analysis

**Valid run:** miniF2F Valid (244), seed 41, budget 8, decoder K, at λ*, for each parent whose head passed V0 and whose λ* > 0.

**Baseline:** the same parity gate as pilot N §4, shared: one gate run serves both pilots.
- **Pass:** pair against the Programme C cells.
- **Fail:** pair against a matched BASE arm on ribeiro, which pilot N also uses.

**Primary:** verified solves of V against BASE, paired by (target, parent) and pooled over the parents that ran (up to 488 pairs). Exact two-sided McNemar, α = 0.05.
- **"Helps":** p < 0.05 and Δ > 0.
- **"Hurts":** the mirror condition.
- Otherwise **"no detectable change"**, with Δ and its exact 95% CI.

**Secondary (descriptive):**
- per-parent counts;
- the λ-slice table;
- head calibration on Valid states (labels from the Valid searches themselves);
- expansions spent on eventually-proved nodes;
- Lean calls and wall time.

**Caveat (stated now):** the head is trained on Mathlib training-split states and applied to miniF2F states, which is a distribution shift. A null may reflect transfer rather than the value idea.

## 7. Implementation checks

1. At λ = 0, the hooked search reproduces the unhooked events and outcomes on 8 Valid targets per parent.
2. The trace wrapper is pure observation: identical outcomes with tracing on and off, on 8 training targets.
3. Label unit cases: a toy graph with branches, a dead end and a close.
4. Head gradcheck in float64.

## 8. Cost and stop rules

**Rates:** pilot N §6 (Euler budget-8 rate, ×2 GPU for the shared card, ×1.5 CPU). Trace and slice searches are on Mathlib training targets, and they are assumed to cost the same as Valid searches.

| item | searches | GPU-h | core-h |
|---|---:|---:|---:|
| trace searches | 824 | 2.2 | 12.1 |
| head training and V0 (frozen trunk; hidden states cached once) | — | 0.3 | 1 |
| λ-slice | 800 | 2.1 | 11.8 |
| Valid V cells | ≤ 488 | 1.3 | 7.2 |
| smoke | 32 | 0.1 | 0.5 |
| **total** | | **≤ 6.0** | **≤ 33** |

The shared `hwcmp50` gate is charged to pilot N. Cap: 10 GPU-h, 60 core-h.

**Stop rules:**
- **Cap check:** after the first 100 trace searches, LVR Ribeiro projects the total from measured rates.
  - If it exceeds a cap, the λ grid shrinks to {0, 1} first.
  - Then the trace set shrinks to the first 206 trace targets, in file order of the split.
  - Each change is recorded before further searches.
- **Too few positives:** if a parent's trace searches yield fewer than 200 positive states, that parent stops after V0 and the result is reported.
- **Infrastructure and GPU-sharing rules:** as in pilot N §6.

**Records:** per-item and per-state records stay private on ribeiro. Git gets aggregates only. The report, `ribeiro_pilotV_report.md`, is written by Science.

## Amendments

### Amendment 0 — 2026-12-29 22:39 CET, before any run: runner code

The runners are in `ribeiro_pilots/` (this commit), with `RUNBOOK.md` giving the exact commands for LVR Ribeiro. The code was tested on swart:
- `rp_tests.py`: canonicalisation, the cycle rule, the Gumbel-Top-k cap and greedy row, labels, AUC, a float64 gradcheck of the head, and the McNemar script;
- `rp_mocktest.py`: the real `pe_kvpolicy.py` (`bc1824e9`) against mocks of the bundle interfaces.
  - `CountingPolicy` equals decoder K exactly.
  - `DivPolicy` keeps K's output contract.
  - The value forward matches K's prefill logits (max |Δ| 1.2e-7).
  - A CYC discard rewinds with `undo()` and returns the bundle's error value.

**Three bindings still need the bundle** (RUNBOOK stage A). They are fixed in Amendment 1, which names the final commit:
- `rp_trace.ERR`;
- `rp_value.JOIN`;
- `rp_hooks.install_value_priority` (pilot V only, the single bundle-specific line, under the λ = 0 identity test).

**Design correction (pilot V §4), before any run.**
- **Head training changes** from "lr 1e-3, ≤ 5 epochs" to **lr 3e-3, ≤ 30 epochs, early stop after 3 epochs without a better calibration log-loss; the best epoch is kept**.
- **Reason:** on a separable synthetic set of 7,000 rows (batch 256), the frozen setting reached only AUC 0.74 in its 140 steps. The corrected setting reaches > 0.9 (`rp_tests.head_learns_auc_gt_0.9`).
- No pilot data existed when this was changed.

### Amendment 1 — 2026-12-29 22:56 CET, before any pilot search: code commit `9c298ac9`

**LVR Ribeiro runs `ribeiro_pilots/` at commit `9c298ac9`**, plus `prover_euler/pe_kvpolicy.py` and `pe_c1_targets.py` from `bc1824e9`, following `ribeiro_pilots/RUNBOOK.md` at that commit.

**Bundle.** The director staged the driver bundle on swart (outer sha256 `7aa290c5…`, identical to the copy Prover-Euler and ribeiro verified). Files read, by sha256 prefix:
- `search.py` `2b00c34b69f89f67`, the file that ran every scored Programme C cell;
- `driver_py.py` `e907a34f38fded73`;
- `mktemp.py` `8d82e95c2b5f3cd8`;
- `eval_policy.py` `5a61e9440891f77d`;
- `driver_body.lean` `dd473f75d383f74e`.

The bundle stays private and off git.

**Bindings, from the bundle code:**
- **`rp_trace.ERR = ("E", [])`:** `Driver.tactic` returns this on an error line. After `E`/`P`, `TheoremSearch` assumes the driver is already at the node and does not undo. After `O` it undoes itself. The CYC discard therefore undoes, checks that the node's goals are restored, and returns `("E", [])`.
- **`rp_value.JOIN = "\n"`:** `TheoremSearch` passes `"\n".join(goals)` to `pol.sample`.
- **Value priority** (`rp_hooks.install_value_priority`): a proxy for the `search` module's `heapq`.
  - Pops and the re-expansion push (key − 2.0) are unchanged.
  - Only a child push is rewritten: key(child) = key(parent) − v(parent) + l + v(child), with v = λ · log max(p, 1e-4) and v(root) = 0.
  - So the bundle's cumulative log-probability key, re-expansion penalties included, gains each node's **own** value term exactly once. At λ = 0 every key is bit-identical.

**Real-harness test** (`rp_realtest.py`, swart). It uses the bundle's unchanged `TheoremSearch` and Lean driver at the training pin, a scripted policy and a toy theorem. All checks passed:
- **CYC:** the tactic that re-creates the root up to hypothesis renaming is discarded (`cyc_root` ≥ 1), and the search still solves and verifies. The base arm expands that renamed node.
- **V:** λ = 0 reproduces the unhooked sequence of sampled goal texts, the solve expansion and the candidates tried exactly. λ = 1 with a stub scorer expands the higher-valued child first.
- **Trace:** identical events and outcome with tracing on, and labels mark the proof path.

**Unchanged:** `rp_tests.py` and `rp_mocktest.py` still pass.

**Not testable on swart:** DIV against the real `EvalPolicy`, because the Programme C model package is not on swart. It is covered by the mock test, which uses the real `pe_kvpolicy`, and by RUNBOOK stage C's smoke checks on ribeiro (base items reproduce the reference; `distinct_first` ≥ 4).

**Order on ribeiro:**
1. RUNBOOK A (the three tests);
2. B (the `hwcmp50` gate, with references from the director's relay of Zahedi's package, check-in 791);
3. C (N);
4. D (V).

### Amendment 2 — 2026-12-29 23:22 CET, before any V trace search: eligible denominators

LVR Ribeiro reported (ribeiro STATUS, 22:12 UTC) that the frozen target builder `pe_c1_targets.py` (`bc1824e9`, training pin) accepts **459 of the 512** pool names. All 53 exclusions fail its single top-level `:= by` shape rule, the same eligibility rule C1 used.

| partition | assigned | eligible | eligible files |
|---|---:|---:|---:|
| trace | 412 | **375** | 344 |
| λ-slice | 100 | **84** | 76 |

**Interpretation (adopted as Ribeiro proposed):**
- The split is unchanged and nothing is replaced.
- The eligible 375 trace targets and 84 slice targets are used for both parents and for every λ: 750 trace searches and at most 672 slice searches.
- The runner already drops ineligible rows before sharding.
- Gates, the AUC rule, the ≥ 200-positives rule, λ selection and the caps are unchanged.

**Cap-check fallback (§8):** "the first 206 trace targets" now means **the first 188 eligible trace targets** in the runner's order, about half of 375. The calibration slice remains 10% of the eligible trace targets' files (seed 7).

**N gate reference, confirmed:** the cached (decoder K) `hwcmp50` reference is the right one for the K-only pilots. The gate passed 100/100 identical with verified counts 7/7 (D8) and 9/9 (RL), so BASE = the paired Programme C seed-41 cells.
