# Learning pilot 2: depth curriculum at 21M (frozen spec)

**Frozen 2026-12-30 04:54 CET, before any Pilot 2 training stage or search · Science (swart).** Director note `aea628e6` (owner decision); plan `3dff82b7`. This is a small version of `depth_curriculum_prereg_draft.md` (42M), run so that the 42M preregistration is not frozen blind. Where this spec differs from the draft or the plan, §9 lists the difference.

## 1. Question

Does continued training at increasing depth r̄ (with input re-injection and truncated backpropagation) make R-LN-21M prove more at r = r̄ than continued training at r̄ = 3 for the same updates? Does more test-time depth then refine rather than drift?

The draft's prior evidence stands: this tests **training at depth**, not untrained extrapolation.

## 2. Base checkpoints and data

**Base:** Pilot 1's ALL fits, `lp1_all_s1` and `lp1_all_s2`. They are R-LN-21M from scratch on the v0.3.2 train split, 4 passes, 59,852 updates, so the dev panel is clean. Their weight hashes are recorded in the Pilot 1 chain log, and the stage runs check them at start.

**Data:** Pilot 1's ALL view (train split, sha256 `0f0d2f4a89a9a17d…`), continued with fresh seeded orders. Stage seed = 100 × training seed + stage index. This is in-sample data beyond pass 4, as stated in the draft.

## 3. Model change (done; parity passed)

`scripts/lp_depth.py` subclasses the frozen TacGen. The Programme C model code is untouched.
- **(a) No depth limit.**
- **(b) Re-injection:** s ← loop_ln(core(A·[s; e])), A ∈ ℝ^{640×1280} initialised to [I, 0], with +819,200 parameters (+3.8%).
- **(c) Truncated backpropagation:** gradients flow through the last K = 8 core iterations only.

**Parity self-test** (CPU fp32, `lp_depth.py`; all passed before this spec):
- with A = [I, 0], logits equal the unmodified model's at r = 1–6 (max |Δ| = 0.0);
- an r = 48 forward equals 48 explicit core applications (0.0);
- at r = 8, the truncated step's gradient equals the full step's (0.0);
- r = 20 against a manual detach (0.0);
- the KV-cached decode equals the full forward at r = 12 (2.4e-7).

## 4. Arms

All arms use `train_tacgen` through `lp_train.py`:
- `init` = the base checkpoint, with a fresh AdamW (0.9, 0.95, wd 0.01);
- 500-step linear warm-up, then **lr 1e-4 constant** (`lr_const`);
- batch 64, clip 1.0, bf16;
- `mb_sort 4`, the gradient-preserving speed-up from Pilot 1;
- training depth r ~ 1 + Poisson(r̄ − 1), capped at 2r̄.

| arm | seeds | stages (updates each) | re-injection | K |
|---|---|---|---|---|
| **DC-inj** | 1, 2 | r̄ = 6, then 12 (8,000 each) | yes | 8 |
| **C3** | 1, 2 | r̄ = 3, 2 × 8,000 (same boundaries) | no | — |
| **C3-inj** | 1 | r̄ = 3, 2 × 8,000 | yes | 8 (inactive at r ≤ 6) |

- Each stage is a fresh `lp_train` run initialised from the previous stage's weights, with a new warm-up. A checkpoint is kept at every boundary.
- 8,000 updates is 0.53 of a pass over the ALL view, so two stages total 1.07 passes.

## 5. Evaluation

**Search:** the Pilot 1 protocol on the 710-theorem dev panel: S3, k 8, T 1, max_calls 160, max_s 600, prefix states, `goal_sep "\n"`, KV decoding, sample seed 11, 5 shards per run. The test-time depth is set with `r_test`.

**Cells, launched in this order;** a cap check (§7) comes before each wave:

| wave | cells |
|---|---|
| 1 (primary) | DC-inj s1, s2 at r = 12 (final, stage-12 checkpoints); C3 s1, s2 at r = 3 (final) |
| 2 (secondary) | DC-inj s1 at r = 3; C3-inj s1 at r = 3 |
| extension (only if a core-h cap raise is approved before wave 2) | DC-inj s1 at r = 24 (H-D3 search test, 2r̄); C3-inj s1 at r = 12 |

The extension exists because search CPU scales with generation work (§8): a depth-24 run costs about 59 core-h, so it cannot fit the 100 core-h cap together with wave 1. Without the extension, H-D3 is read from the mechanism diagnostics only (NLL, residual, agreement up to r = 48), and the search cells are reported as not run.

**Mechanism diagnostics (no search; `scripts/lp_nll.py`)** at every stage boundary, for each fit:
- teacher-forced NLL per character on 2,000 fixed dev-split ALL and ATOM pairs, at r ∈ {1, 2, 3, 6, 12, 24, 48};
- the fixed-point residual ‖s_{t+1} − s_t‖ / ‖s_t‖ over 48 iterations, on 200 dev pairs;
- greedy agreement between r and r + 1, at r ∈ {3, r̄, 2r̄}, on 200 dev goals.

## 6. Hypotheses and decision rules

**H-D1 (primary).** DC-inj at r = r̄_last against C3 at r = 3, both final, verified solves on the dev panel. Paired by (theorem, seed), 2 × 710 = 1,420 pairs. Exact two-sided McNemar.
- **"Depth training helps":** p < 0.05, pooled Δ > 0 and Δ > 0 in both seeds.
- **"Hurts":** the mirror condition.
- Otherwise **"no detectable difference"**, with Δ and its exact 95% CI.

**H-D3 (refinement, descriptive):** DC-inj s1 at r = 2r̄ = 24 against r = r̄ = 12. "Refines" iff solves at 2r̄ are within −2 points of r̄ and the residual falls over iterations. Otherwise "drifts". The search part needs the extension (§5); without it, H-D3 reports the residual and the NLL at r = 12 against r = 24 and 48 only.

**Stabilizer separation, descriptive:** C3-inj at r = 3 against C3 s1 at r = 3. The interpretation rule is the draft's: a depth gain is attributed to depth only if it exceeds C3-inj's gain over C3.

**Matched inference compute (descriptive):** DC-inj at r costs ≈ (2 + 2r)/8 of C3's generation FLOPs per token. Measured GPU time per run is reported next to every cell.

## 7. Stop rules and cap

- **Divergence (per arm; checked automatically at every stage boundary by `scripts/lp_pilot2_train.sh`):**
  - a non-finite logged loss;
  - an in-training dev NLL per character (2,000 fixed dev ALL pairs, at 4,000 and 8,000 updates) above 2× the base checkpoint's final dev NLL;
  - for DC-inj stages, a fixed-point residual at iteration r̄ above the residual at iteration 2 (the `lp_nll.py --resid 48` diagnostic, 200 dev pairs).
  - The arm stops at that boundary; the other arms continue; the stop is reported. (§9.7 explains the change from the draft's wording.)
- **No search-based futility stop:** searches run only after training (§9.3).
- **Cap ≤ 20 GPU-h and ≤ 100 core-h,** counted from gpucoord wall-hours and systemd CPU accounting.
  - Before each training stage and each search wave, the remaining projection is recomputed from measured rates.
  - If it would exceed the cap, that stage or wave does not launch, and the report states what was not run.
  - **Implementation:** before each stage, the chain requires used P2 GPU-h (gpucoord tickets `lp2_*`, `lp-tput-p2`, `lp-probe-p2*`) + the §8 projection of every stage not yet run + the §8 projection of wave 1 ≤ 20. Before wave 2, the same check uses the measured wave-1 cost and the wave-2 projection. The pre-wave checks cover both GPU-h and core-h. The per-stage training check uses GPU-h; training CPU is ≈ 1 core per GPU-h, so it is negligible against the core-h cap.
  - **Order:** DC-inj s1 r̄ 6, s2 r̄ 6, s1 r̄ 12, s2 r̄ 12; C3 s1 (2 stages), C3 s2 (2); C3-inj s1 (2). Pilot 1's remaining fits and search share the GPU through the gpucoord FIFO.

## 8. Projection (measured rates)

**Measured rates** (L40S, `mb_sort 4`, gpucoord wall-hours):
- **Training** (smoke `tput_p2`, 900 updates each from a 21M checkpoint, DC-inj with K = 8): r̄ 6 at 4.55, r̄ 12 at 3.26, r̄ 24 at 2.36 updates/s.
  - Plain r̄ 3 runs at 8.8 updates/s (Pilot 1).
  - C3-inj at r̄ 3 is unmeasured; projected at the r̄ 6 rate, an upper bound.
- **Search, probe A** (3 processes, one per depth): per-theorem search time 13.4 s at r = 3, 96.6 s at 24, 178 s at 48.
- **Search, probe B** (wave-1 shape: 10 processes at r = 24 and 10 at r = 3, 600 s):
  - The GPU stayed at 99–100%, so search is GPU-bound at this concurrency.
  - Per-theorem time was 287 s at r = 24 and 66.7 s at r = 3. That implies **≈ 2.5 GPU-s per theorem at r = 3**, and ≈ 2.5 × (2 + 2r)/8 at depth r (≈ 18 at r = 24, measured 7.2× in probe A).
  - CPU was ≈ 36 core-s per theorem at r = 3 and ≈ 300 at r = 24. CPU scales with generation work, because kernel launches are CPU-side.
- **Caveat:** probes used a weak smoke checkpoint that spends the full 160 calls on almost every theorem. Trained checkpoints solve about 20% early, so these rates are upper bounds.

| item | GPU-h | core-h |
|---|---:|---:|
| smokes and probes, done (`lp-tput-p2`, `lp-probe-p2`, `lp-probe-p2b`) | 0.80 | ≈ 3 |
| training, 10 stages with stage-boundary diagnostics (§4) | 6.1 | ≈ 8 |
| wave 1: 2 runs at r = 12 + 2 at r = 3 (2,840 searches, +15% tail) | 4.8 | ≈ 60 |
| wave 2: 2 runs at r = 3 | 1.2 | ≈ 14 |
| **total** | **≈ 12.9** | **≈ 85** |
| extension (not in the cap): r = 24 run + r = 12 run | ≈ +5.9 | ≈ +82 |

Caps are 20 GPU-h and 100 core-h. Core-h binds first, which is why the deep cells are an extension.

## 9. Deviations from the draft and the plan

1. **Scale and base:** R-LN-21M fresh on the train split (Pilot 1 ALL), not the v0.3.2 R-LN-42M checkpoints. The dev panel is clean for these models.
2. **Optimizer:** fresh AdamW with a 500-step warm-up per stage. The draft resumes the pass-4 optimizer state, but `train_tacgen` saves no optimizer state.
3. **Stage length and depth range:** 8,000 updates instead of one pass (14,963), and the last stage is r̄ = 12 instead of 48/96, to fit the 20 GPU-h cap. Search cost scales with generation FLOPs (§8): a depth-24 primary would need about 8 GPU-h of search for wave 1 alone. The pre-freeze draft had a third stage at r̄ = 24; it was cut before freezing, on the measured search cost and with no outcome data. Because searches run only at the end, there is no per-stage futility check.
4. **Evaluation:** the dev panel instead of miniF2F Valid (director rule for these pilots). There is no Dense-F control and no 128-expansion matched-FLOP runs (cost). Matched compute is reported descriptively.
5. **DC-prog** (the progressive-loss arm) is not run.
6. **Hosts:** swart only. Ribeiro is used for pilots V and N.
7. **Divergence rule wording:** the draft's "training loss over 500 updates" is not logged by `train_tacgen` (one batch loss per 4,000 updates). The in-sample batch loss of the base is also small and noisy (0.23 at the end of `lp1_all_s1`). The rule therefore uses the fixed dev NLL, as Pilot 1's divergence rule does.
8. **Known caveat: the bases overfit.** `lp1_all_s1` reached its lowest dev NLL (0.633) at 25,000 updates and ended at 0.732 (4 passes). Pilot 2 adds 1.07 passes of in-sample data to every arm. C3 and C3-inj see the same data, so H-D1 stays a matched comparison, but absolute solve levels may fall with continued training. Dev NLL at each boundary is reported for every arm.

## 10. Code at freeze

Repository files at freeze (the freeze commit pins them):
- `scripts/lp_train.py`: sha256 `f20b513987cf2d80…`
- `scripts/train_tacgen.py`: sha256 `869025fb7c92c7d6…`
- `scripts/lp_depth.py`: sha256 `0b5fc55a7a212a1f…`
- `scripts/lp_nll.py`: sha256 `096f1b300f658118…`
- `scripts/m4_search.py`: sha256 `abb4f9eeb2abedf1…`
- `scripts/lp_pilot2_train.sh`: sha256 `f11a5c02d68f27e5…`
- `scripts/lp_pilot2_search.sh`: sha256 `dae9f09ee0c52f12…`

**Base checkpoints** (checked by the chain at start):
- `lp1_all_s1/weights.pt` sha256 `d0f28229aea5c630…`
- `lp1_all_s2/weights.pt` sha256 `7197cdddd01076d0…`

**Launch:** `W1=4.8 SHA_S2=7197cdddd01076d0cdd2ce7b54678383f898d1920f70f6e6406affab709650c9 scripts/lp_pilot2_train.sh` in tmux `lvr-jobs`. Searches use `scripts/lp_pilot2_search.sh` under one gpucoord ticket per wave.
