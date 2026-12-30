# Pilot A: negative-aware tactic loss on Lean-rejected tactics (spec for January)

**Written 2026-12-30 21:33 CET, Science (swart), before any data.**
- **Request:** director, recipe Addendum 5 (b9a2a19f), from the auditor's note.
- **When:** runs in January, after F1–F4. **The director approves before launch.**
- **Data:** dev data only. No benchmark item (miniF2F, PutnamBench, dev panel) is used for negatives, training or λ selection.
- **Toolchain:** swart already runs Lean 4.37.0-rc2 / Mathlib 0c200c9b (`/tmp/lvr-spongn/lean/prover`), the January pin. No migration is needed.

## 1. Question and mechanism
**Question.** Does training the policy to lower the probability of tactics Lean *rejected* in its own searches raise the dev-panel solve rate at a matched Lean-call budget, compared with positive-only training of the same size?

**Mechanism.**
- At 160 calls a search spends a large share of its budget on rejected calls: unknown identifiers, type mismatches, failed instance synthesis.
- A loss that pushes probability off these on-policy errors should cut the rejected-call fraction. That frees calls for useful expansions.
- **Mechanism prediction, measured:** the rejected-call fraction per search falls in N relative to P.
- **Reading:** a solve gain *without* a lower rejected fraction is reported as unexplained, not as support for the mechanism.

## 2. Arms (21M, 2 seeds)
**Parents.** The ATOM-4p parents `learnpilots/runs/lp1_atom4p_s{1,2}`: R-LN-21M, ATOM v1, 17,944 steps. Each arm fine-tunes the parent of its own seed.

| arm | batch per step | loss |
|---|---|---|
| **P** (positive-only control) | 80 positive rows | tactic CE (`train_tacgen` loss) |
| **N** (negative-aware) | 64 positive rows + 16 negatives | tactic CE on positives + λ · sequence-level unlikelihood on negatives |

- **Positives:** ATOM v1 train rows. v1 is the parents' own view, so P is a pure continuation and the matched-update control.
- **Negative loss:** `L_neg = −log(1 − p_θ(a|s))` with `p_θ(a|s) = exp(Σ_t log p(a_t | s, a_<t))` over the tactic tokens plus EOS, and p clamped to ≤ 1 − 1e-6.
  - The sequence-level form only penalises rejected tactics the model still rates as likely.
  - Token-level unlikelihood is not used. It would also penalise valid shared prefixes such as `rw [` or `exact`.
- **Matched compute:** both arms process 80 sequences per step. Fine-tune 3,000 steps at lr 1e-4, constant after a 100-step warm-up (as F4), bf16 and goal_max 1,200. Actual token counts per arm are reported; the gate counts as matched if they are within 5%.
- **Implementation:** a wrapper (`pa_train.py`) in the `fo_train.py` style. `train_tacgen.py` and `m4_search.py` stay untouched. CPU tests:
  - at λ = 0, N's gradient equals P's on the same batch;
  - the unlikelihood term is finite as p approaches 1;
  - negatives never enter the positive CE.

## 3. Negatives
**Source.** `fails` records in the F4 label-search dumps (`learnpilots/f4/labels/c0–c3`, plus `c6–c9` if the extension ran):
- Mathlib **train** targets only;
- sampled by the matching parent (cells c0/c1 from s1, c2/c3 from s2), so the negatives are on-policy for the seed that uses them;
- each record carries {node, tac, logp, Lean message}, and the goal comes from the tree node.
- The F4 OOD cells (c4/c5, dev split) are **not** used.

**Filters** (aggregate counts reported for each):
1. Drop non-rejections: timeouts, heartbeat or recursion limits, REPL restarts and replay failures. These are matched on the message.
2. Drop a (goal, tactic) pair if the same tactic succeeded on the same goal text anywhere in the dumps, or appears as a train pair for that exact goal.
3. **Harness-artefact check.** Count negatives that equal the ground-truth train tactic for the same theorem and goal. **If these exceed 2% of negatives, stop and investigate** before training: they would mean the harness rejects tactics that are valid.
4. Caps: at most 4 negatives per goal node and 64 per search, so hard theorems do not dominate.

**Pre-flight report** (aggregates only):
- negatives per seed;
- message-category mix;
- tactic-length distribution;
- the share of negatives whose logp is above −2.

**Fallback.** If fewer than 20,000 filtered negatives exist per seed (for example if F4 labels did not run), run a dedicated collection search with the Pilot 1 protocol plus `log_fail`.
- It covers 2,000 fresh train targets per parent, file-disjoint from F4.
- Cost: about 2 GPU-h and 17 core-h, inside the cap.

## 4. λ selection (seed 1 only; non-panel dev theorems)
- **Candidates:** N with λ ∈ {0.1, 0.3, 1.0}, plus P.
- **Selection set:** the 200 theorems of F4's `ood_beta` list. These are dev split, file-disjoint from the panel, and selected with F4's stricter panel exclusion. The Pilot 1 search protocol is used.
- **Rule:** pick the λ with the most solves; ties go to the smaller λ. λ* is frozen in a committed note before any panel search.
- **Early stop:** if the best N arm solves *fewer* `ood_beta` theorems than P, Pilot A stops with no panel search and the result is reported as negative.

## 5. Readout and decision
**Readout.**
- Search: the dev panel (710 keys) with the Pilot 1 protocol (S3, k 8, T 1, 160 calls, 600 s, prefix states, KV, sample_seed 11, r_test 3, 5 shards, MemoryMax 96G), so calls are matched.
- Arms: 2 seeds × {N(λ*), P}, with the Pilot 1 coverage assertion.
- Analysis: paired exact McNemar on pooled 1,420 pairs, plus a per-seed Δ.

**Keep N** only if all three hold:
- Δ ≥ +1.5 points (≥ +22 / 1,420);
- exact McNemar p < 0.05;
- Δ > 0 in **both** seeds. This is my addition, for consistency with Pilot 1 and F4.

Otherwise N is dropped and the result is reported as negative for this testbed.

**Secondary results** (reported, not gating):
- the rejected-call fraction per search (the mechanism check above);
- tactic-only dev NLL on positives. A rise of more than 0.01 against P is flagged as a likelihood cost;
- distinct tactics per expansion (a check for diversity collapse);
- solves of P against the parents' Pilot 1 panel runs (a sanity check that continued training alone is neutral).

**Scale and reversal.** The test is at 21M only. A keep means "carry N into the January posttraining recipe as an option at 100M", not "adopt it at 100M". Reversal: if the January 100M posttraining shows a higher rejected-call fraction with N than without, N is removed.

## 6. Cost and stopping
| step | GPU-h | CPU core-h |
|---|---|---|
| fine-tunes: 4 at seed 1 (3 λ + P), 2 at seed 2 (about 0.12 each, from the 2,062 s parent run scaled by sequences) | 0.75 | small |
| λ selection: 4 × 200 searches | 0.85 | 7 |
| panel: 4 × 710 searches | 3.0 | 24 |
| fallback negative collection (only if needed) | 2.0 | 17 |
| **total (with fallback)** | **4.6 (6.6)** | **31 (48)** |

- **Cap:** 10 GPU-h and 60 core-h.
- **Scheduling:** every GPU job goes through `gpucoord`. Searches use a fresh REPL per item under `systemd-run --user --scope -p MemoryMax=96G`, with RSS watched.
- **Stop rules:** the harness-artefact check (§3), the `ood_beta` early stop (§4), and the cap.
- **Privacy:** negatives and per-item records stay private (`/tmp/lvr-spongn`, mode 600). Git gets aggregates only.

## 7. Related work (positioning, not a claim of novelty)
- **Unlikelihood training:** Welleck et al., 2019.
- **Failed proof attempts:** in GPT-f-style provers (Polu & Sutskever, 2020; Polu et al., 2022) they mostly serve as **value or outcome** targets, not as policy negatives.
- **Recent work:** which recent Lean provers already use rejected tactics as policy negatives is **unchecked here**. The January literature pass will cover it.
- **Pilot A** is a matched, on-policy, budget-controlled test of the idea in this testbed.
