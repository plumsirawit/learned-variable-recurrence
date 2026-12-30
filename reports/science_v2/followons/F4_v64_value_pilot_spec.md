# F4: V64 pilot (value as 64 bin tokens in the policy's vocabulary), frozen spec

**Written 2026-12-30 20:03 CET, Science (swart), before any data.** Director request (08bdbc40). **Plum's default holds: V64 is dropped if it fails the gate or the decision rule.** Exploratory; dev data only. No benchmark item (miniF2F, PutnamBench, dev panel) is used for labels, training or β selection.

## 1. Question

Can a value read from the policy model itself raise verified dev solves at a matched search budget? The value is an expectation over 64 bin tokens and is used in best-first priority.

## 2. Why Ribeiro's V stopped, and how this design clears it

Ribeiro's V0 gate needed AUC > 0.6 and **at least 200 positive states**. It failed on the positives count: searches at 8 expansions leave about 2.4–2.8 states, and about 1.2 positive states, per solved search.

V64 changes the label source in three ways:
- **160-call S3 searches** with the `dump` key, which writes the full tree of every search. This gives tens of states per search, not about 3.
- **Several thousand training-split targets**, not a few hundred.
- **A positive-count pre-flight** after the first 500 targets, which can scale the target count up before any training (§4).

The projection in §4 gives about 4× the required positives in the calibration split alone.

## 3. Parent, labels and model

**Parents:** ATOM-4p s1 and s2, the best Pilot 1 arm (R-LN-21M, trained on the v0.3.2 train split only). r = 3 throughout.

**Label targets:** 4,000 theorems drawn with seed 64 from `train_theorems.jsonl` (96,989 theorems), excluding any theorem in the 231 panel files.
- **Why train theorems:** the parents saw these pairs in training, so solve rates are inflated against dev. That is acceptable for *learning* a value. It is why the gate is also checked on non-panel dev theorems (below).
- **Search:** S3, k 8, 160 Lean calls, 600 s, sample seed 11, `dump` on, harness v2 with prefix states and cold verification. Each parent searches half the targets.
- **Out-of-distribution check set:** the 604 dev theorems in the 114 non-panel files, searched the same way. Not used for training. Part of it is used for β selection (§5).

**Labels**, per state in a dumped tree:
- **Positive:** a state on the cold-verified proof path. Target value γ^d, with γ = 0.9 and d = remaining tactic steps to proof on that path.
- **Negative:** a state in an *unsolved* search. Target 0. At most 40 states per tree, sampled uniformly, so that large failed trees do not dominate.
- **Excluded:** off-path states in solved trees. Their label is ambiguous.
- **Split:** theorem-disjoint, 70 / 10 / 20 into train / val / **cal** (gate).

**Model (`v64` option in the trainer, default off):**
- Add 65 tokens to the vocabulary: one query token `<V>` and 64 bin tokens `<b0>`…`<b63>`. Bin centres are (i + 0.5)/64. Extend the embedding and head, with new rows at the init std.
- Value example: `[goal] <V>`. Loss is CE over the 64 bin tokens only (restricted softmax) at the `<V>` position. The target is two-hot on the neighbouring bins of the scalar target.
- **Value:** V(s) = Σ_b p_b · centre_b, a single forward pass with no decoding.
- **Unit checks:** with `v64` off the trainer is bit-identical. Value-only batches leave policy logits on non-value positions unaffected at step 0. The expectation is in [0, 1].

## 4. Gate G-V (before any search with value; checked on the cal split)

**Pass requires all of:**
1. **at least 200 positive states** in cal;
2. **cal AUC ≥ 0.70,** with the 95% theorem-bootstrap lower bound > 0.60;
3. AUC > 0.60 on states from the 604-theorem out-of-distribution set (reported with its count; if that set has fewer than 30 positives, this check is descriptive only).

**Pre-flight:** after the first 500 targets, project the cal positive count. If it projects below 300, raise the target count to 8,000 (cost +4.2 GPU-h, inside the cap). If even 8,000 would project below 200, **stop and drop V64**.

**Failure:** if G-V fails, **stop and drop V64** (Plum's default) and report the AUC and counts.

**Projection:** assume a train-theorem solve rate of about 25% (dev is about 17% at 21M), so about 1,000 solved targets with about 3.5 on-path states each, i.e. about 3,500 positives and about 700 in cal.

## 5. Fine-tune and search arms (only after G-V passes)

**Fine-tune**, from each parent:
- 3,000 steps, bs 64, lr 1e-4 constant after 100 warm-up steps, AdamW;
- each batch is 75% ATOM-view policy rows and 25% value rows from label-train.

**Arms:**

| arm | model | search priority |
|---|---|---|
| **C** (control) | policy-only fine-tune, same 3,000 steps with 100% policy rows | cum logp (unchanged) |
| **V0** | V64 fine-tune | cum logp; **β = 0**, which isolates the multitask effect |
| **Vβ** | V64 fine-tune | cum logp + β · log max(V, 1e-3) |

- **Value cost:** V is computed once per new node, in the same batch as expansion scoring. Its compute counts against the same 600 s clock and 160 Lean calls.
- **β selection:** β ∈ {0.5, 1, 2} on 200 of the 604 out-of-distribution dev theorems, parent s1 only, by verified count (ties go to the smaller β). Those 200 are then dropped from the out-of-distribution AUC check.
- **Readout:** the dev panel (710 keys), the Pilot 1 protocol, 2 seeds × 3 arms. Coverage assertion as in Pilot 1 §10. Analysis by `lp_pilot1_analyze.py`-style paired McNemar.

## 6. Decision rules (stated before data)

**Primary: Vβ vs C,** pooled over 2 seeds (1,420 pairs).
- **Keep V64** if Δ ≥ +1.5 points (+22 / 1,420), exact McNemar p < 0.05, and Δ > 0 in both seeds.
- **Otherwise drop V64.**

**Secondary (descriptive):**
- V0 vs C: does the multitask value loss help or hurt the policy?
- Vβ vs V0: the search-time value effect.
- Calibration: Brier score and reliability on cal.
- Node-count efficiency: solves by expansion 40 / 80 / 160.

If kept, the January use is a proposal under a separate approval.

## 7. Host, cost and cap

**Host: swart,** which has the Mathlib harness, the Lean environment, both parent checkpoints and the label pool. Its one L40S frees at about 07:00 on 31 Dec when the follow-on queue ends. Every step is a gpucoord ticket. OOM rules apply (fresh REPL per item, MemoryMax=96G scope).

**Engineering**, Science on CPU tonight with smoke tests before any ticket:
- the `v64` trainer option;
- the label builder from `trees_*.jsonl.gz`;
- the β priority term in `m4_search` under a new `value` spec key, default off and bit-identical.

**Projection** (21M search about 0.75 GPU-h and 6 core-h per 710 searches, from Pilot 1):

| step | GPU-h | core-h |
|---|---|---|
| labels: 4,000 + 604 targets | about 4.9 | about 40 |
| fine-tunes: 2 arms × 2 seeds | about 1.0 | 4 |
| β selection | about 0.6 | 5 |
| panel search: 6 cells | about 4.5 | 38 |
| **total** | **about 11** | **about 87** |

**Cap: ≤ 16 GPU-h, ≤ 130 core-h,** including the conditional 8,000-target pre-flight. Stop at the cap with a partial report.

**Timeline if approved by about 07:00, 31 Dec:**
- labels 07:00–12:00 (gate result by about 12:30);
- fine-tunes and β selection to about 15:00;
- panel search to about 19:30.

Anything not finished by 23:59 continues on swart at its 1 Jan priority, or stops at the director's choice.
