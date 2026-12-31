# M1: Muon vs AdamW for January, the decision check (DRAFT for director approval)

**Science (Fred, swart), 31 Dec 2026, 23:31 CET.** For Eigen (director); Plum decides adoption.
- **Basis:** `followons/F3_analysis.md`; Eigen's request of 31 Dec 23:30.
- **Status: draft.** Nothing runs before approval.
- Dev data only. No benchmark item is used.

## 1. Decision this serves

**Decision:** January pretraining (5e20 FLOPs, R-LN-inj-165M, D-165M, D-330M) with **Muon** or with **AdamW + cosine**. The spec freezes on 4 Jan 23:59.

F3 found that Muon lowers tactic-only dev NLL by about 0.02 nats/char at 5M, in all 7 completed matched comparisons, but:
- **(i)** the frozen rule is incomplete (one D4 run is missing);
- **(ii)** the Muon lr winner, 0.01, sits at the **low edge** of its grid;
- **(iii)** the gain is **NLL only**, and NLL has misranked verified search three times this chapter (Pilot 1, Probe 1, F4).

M1 closes all three with the least compute that can still change the decision.

## 2. Part A: F3 completion (5M, NLL)

**Host:** swart L40S, the same card type as F3 (Zahedi L40S). **Pin:** `fo_jobs` rev 4, `692bade2`, unchanged. bf16, same data, vocabulary, seeds and recipe.

| Item | Spec | Purpose |
|---|---|---|
| A1 | D4, Muon lr 0.01, warmdown, seed 1, 30k steps, plus its NLL | completes F3's D4 Muon cell (the occupancy stop) |
| A2 | Muon lr **0.005**, cosine, seed 1, 10k steps (grid protocol), R-LN-inj and D4 | tests the low-edge lr |

The host change (Zahedi → swart, same card type and precision) is labelled. A1 is compared with F3's Zahedi cells, so cross-host nondeterminism of about 0.001 is far below the 0.005 threshold.

**Rules A** (stated before data):
- **A1:** F3's frozen rule is re-evaluated with A1 filled in. "Muon helps in D4" requires all four D4 differences < −0.005. Today three are −0.020 to −0.022.
- **A2:** if lr 0.005 beats 0.01 by more than 0.005 dev NLL at 10k in **either** architecture, the January Muon lr is 0.005, scaled by the runner's shape rule. Otherwise it is 0.01.
  - If 0.005 wins, the lr optimum may be lower still. That is reported, but no further grid runs.

## 3. Part B: verified-search sanity check (21M ATOM-4p, swart dev panel)

**Why 21M ATOM-4p and not 5M:**
- At 5M the panel solve counts are low (40–65 of 710 per seed) and the seed spread is large (65 vs 40 for one arm). The F2 interval was [−1.6, +0.8] points.
- ATOM-4p at 21M solves about 2× more (126 / 121), uses the **January view** (ATOM), and its **AdamW search cells already exist** (Pilot 1, `lp1_atom4p_s{1,2}`, same swart harness and protocol). So only the Muon arm needs training and search.

**Engineering (CPU, before any ticket):**
- Add `optim: muon` to `scripts/lp_train.py` by importing the Muon class from `fo_train.py`: Muon on 2-D block matrices, AdamW at the recipe lr on the rest. Default `adamw`.
- Unit check: the default path is bit-identical to `lp1_atom4p` at a fixed seed (as in `fo_tests.py`).
- bf16 smoke run on CPU; tiny search shard (GPU preflight rule).

| Item | Spec | GPU-h |
|---|---|---|
| B0 | Muon lr mini-grid at 21M: {0.005, 0.01, 0.02}, seed 1, 4,000 steps with cosine over 4,000. **Symmetric:** AdamW {1.5e-4, 3e-4, 6e-4} on the same protocol. Select by dev NLL at 4k. | about 0.8 |
| B1 | ATOM-4p with Muon at the B0 winner, seeds 1 and 2. Same recipe as `lp1_atom4p`: 17,944 updates, bs 64, warm-up 1,000, `mb_sort` 4, r̄ = 3. | about 1.2 |
| B2 | Dev-panel search of the two B1 checkpoints. Pilot 1 protocol: S3, k 8, 160 calls, 600 s, prefix states, KV, sample seed 11, r_test 3, cold verification. | about 0.8 |
| B1′ (contingency) | Only if B0's AdamW winner is **not** 3e-4: retrain the AdamW arm at its winner (2 seeds) and search it, so the comparison is symmetric. | +2.0 |

**Harness note:**
- swart's `m4_search` harness on Lean 4.37.0-rc2 / Mathlib 0c200c9b is **not** Eagle's driver v2.
- Both arms use the same swart harness, protocol, host and dev keys. Cold verification is the only accept gate, and it catches false closes.
- These counts are internal paired counts. They are never compared with driver-v2 numbers.

**Rules B** (stated before data; paired by (key, seed), 1,420 pairs, exact McNemar, conditional exact 95% CI, `scripts/lp_pilot2_analyze.py` statistics, coverage assertion as in Pilot 1 §10):
- **Search non-inferiority:** Muon − AdamW pooled Δ ≥ 0 **and** the lower 95% bound > −1.5 points.
  - The −1.5 margin is about the ATOM-4p gain (+1.9). A loss of that size would cancel the January view's benefit.
- **Search harm:** Δ < 0 with p < 0.05.
- **NLL at 21M:** Muon below AdamW in both seeds (descriptive check that F3 transfers).

## 4. Adoption rule (Plum decides)

**Adopt Muon for January** only if all three hold:
1. Rule A1: "Muon helps" holds in D4. F3's adoption condition is then met in both architectures.
2. Rule B passes search non-inferiority.
3. There is no search harm.

The lr is set by A2, or by B0 if the 21M winner differs. In that case the January lr follows the B0 winner, scaled to 165M by the runner's shape rule.

**Otherwise keep AdamW + cosine** (the default). If Muon wins NLL but shows search harm, that is reported as a fourth NLL-vs-search disconnect.

## 5. Cost, cap, host, timeline

- **Cost:** about 4.0 GPU-h, or about 6.0 GPU-h with B1′.
- **Cap:** ≤ 6 GPU-h and ≤ 30 core-h (search about 5.5 core-h per cell; training about 2 core-h per GPU-h). Stop at the cap with a partial report.
- **Host:** swart L40S only, every step a gpucoord ticket, OOM rules for all Lean work. No Euler time, since Eagle is on the runner shakedown. No zahedi.
- **Timeline after approval:**
  - CPU engineering and tests: about 3 h.
  - A1 + A2 + B0: about 2.5 h wall.
  - B1: about 1.2 h, with two fits in parallel at `vram_frac` 0.45.
  - B2: about 1 h.
  - Analysis: 1 h.
  - Approval by 1 Jan midday leaves the result on main by **2 Jan evening**, two days before the 4 Jan freeze.

## 6. Limits

- 5M and 21M are far from 165M. M1 tests whether Muon's NLL gain survives into verified search at small scale, not whether it scales.
- The lr shape-scaling to 165M is an assumption. Eagle's shakedown (both optimisers, loss curves at 165M) is the only in-scale evidence before 6 Jan.
- B1 uses ATOM-4p's short horizon (17,944 updates, 1.2 passes). Muon's relative advantage may differ over January's longer run.
- **Pilot A stays on hold until after the 6 Jan launch,** as the director asked.
