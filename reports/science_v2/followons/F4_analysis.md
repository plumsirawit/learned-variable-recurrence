# F4 analysis: V64 value head (gate + dev-panel search)

**Science (Fred, swart), 31 Dec 2026, 18:00 CET.**
- **Spec:** `F4_v64_value_pilot_spec.md`, frozen 30 Dec 20:03 before data, with its addendum.
- **Analysis:** `scripts/f4_analyze.py`, pinned at `e4667e77` before the panel finished. At pin time the panel was about 25% done, and only running verified totals per cell had been seen.
- Executed on swart under gpucoord, following the OOM rules.
- Dev data only. No benchmark item was used. Aggregates only; per-item records stay in `/tmp/lvr-spongn/learnpilots/f4`.

## Headline (plain language)

We taught the 21M recurrent prover to also predict, for each proof state, how likely search from that state is to succeed (a "value head"), and then used that prediction to steer the proof search.
- **The value head learned a real signal:** it ranks states well, with AUC 0.88–0.92 on held-out data, in both seeds.
- **Using it did not find more proofs; it found fewer.**
  - With value-guided search, the model verified **20 fewer of 1,420** dev theorem-seed pairs than the plain fine-tuned control (−1.4 points, p 0.035), negative in both seeds.
  - Most of the loss comes from training the extra head: the same model without value guidance is 17 behind (p 0.09). The guidance itself adds nothing (−3, p 0.75).
- **Recommendation: drop V64 for January**, as the frozen rule requires. Plum's default holds. Plum decides adoption.

## Gate G-V (passed, both seeds)

| Seed | Cal AUC [95% CI] | OOD AUC [95% CI] | Cal Brier | Mean V, pos / neg (cal) |
|---|---|---|---|---|
| 1 | 0.876 [0.855, 0.897] | 0.879 [0.828, 0.927] | 0.028 | 0.300 / 0.037 |
| 2 | 0.908 [0.890, 0.926] | 0.920 [0.880, 0.953] | 0.022 | 0.228 / 0.024 |

- **Labels:** train 1,383 positive / 47,304 negative states. The cal split has 14,357 states (433 positive); OOD has 2,356 (59 positive).
- **Fine-tunes:** 3,000 steps at lr 1e-4. Dev NLL: V64 1.105 / 1.110, policy-only control 1.097 / 1.140.
- **β selection** on 179 OOD theorems (seed-1 V64): β 0.5 → 20, **β 1 → 22**, β 2 → 21. β* = 1.

**Caveat on the AUC.** States are pooled across theorems, so the AUC includes **between-theorem difficulty**: easy theorems yield many positive states. A high AUC therefore does not show that V ranks states **within** a search tree, which is the only thing that matters for search priority. The null for Vβ vs V0 is consistent with weak within-tree ranking. A within-theorem AUC would test that, if this line is revisited.

## Panel search

Pilot 1 protocol: 710 keys × 2 seeds, S3, k 8, 160 calls, 600 s, prefix states, KV, sample seed 11, r = 3.
- The coverage assertion passed: 710 keys and the 23-key fallback set in every cell.
- Clock-cut share was 0 in every cell, with one verify failure per cell.

| Cell | Seed 1 verified | Seed 2 verified | Pooled /1,420 |
|---|---|---|---|
| C (policy-only fine-tune) | 128 | 117 | 245 |
| V0 (V64, β = 0) | 114 | 114 | 228 |
| Vβ (V64, β = 1) | 111 | 114 | 225 |
| Parent ATOM-4p (Pilot 1, no fine-tune) | 126 | 121 | 247 |

Paired by (key, seed), exact McNemar. The CI is the conditional exact 95% CI; the bootstrap resamples the 231 files.

| Contrast | Arm only / other only | Δ (points) | Per seed | p | 95% CI | File bootstrap 95% |
|---|---|---|---|---|---|---|
| **Primary: Vβ − C** | 31 / 51 | **−20 (−1.41)** | −2.39 / −0.42 | **0.035** | −2.62, −0.09 | −2.54, −0.26 |
| V0 − C (multitask effect) | 35 / 52 | −17 (−1.20) | −1.97 / −0.42 | 0.086 | −2.47, +0.16 | −2.41, −0.07 |
| Vβ − V0 (search-time value) | 18 / 21 | −3 (−0.21) | −0.42 / 0.00 | 0.75 | −1.09, +0.70 | −1.29, +0.84 |
| C − parent (fine-tune effect) | 41 / 43 | −2 (−0.14) | +0.28 / −0.56 | 0.91 | −1.45, +1.18 | −1.11, +0.81 |

- The 687-key sensitivity check, without the prefix fallbacks, gives the same results: −20, p 0.035; −17, p 0.086; −3, p 0.75.
- **Spec §6 rule:** keep requires Δ ≥ +22, p < 0.05 and Δ > 0 in both seeds. The observed Δ is −20, so **DROP V64**.
- The primary is significantly **negative**. That is a harm, beyond "no gain".
- **Node-count efficiency:** every arm reaches its final count by 32 expansions. The curves do not separate in V64's favour:
  - by 8 expansions: C 85 / 86, V0 89 / 78, Vβ 87 / 83;
  - by 16 expansions: C 111 / 113, V0 107 / 107, Vβ 104 / 106.

## Reading

1. **The policy-only fine-tune leaves the parent unchanged** (−2, p 0.91). The comparison is therefore not confounded by a fine-tune that is bad in itself.
2. **The value loss tends to hurt the policy** (V0 − C −17, p 0.09; the file bootstrap excludes 0). The 3,000-step multitask fine-tune shares the trunk, and the value term costs the policy some search ability. The dev NLL does not show this clearly (V64 1.105 / 1.110 vs control 1.097 / 1.140), which is another case of NLL misranking search.
3. **Value guidance at β = 1 adds nothing** (−3, p 0.75). A calibrated-looking head did not change which theorems are found within 160 calls.
4. **Consistent with Ribeiro pilot V,** where the value head stopped at V0 with too few positives. Two value-head attempts at this scale have produced no search gain.

## Cost

From the gpucoord ledger: **10.34 GPU-h** in total, within the cap of ≤ 16 GPU-h and ≤ 130 core-h.

| Ticket | GPU-h |
|---|---|
| Labels | 2.97 |
| Label extension (pre-flight fired) | 2.73 |
| Fine-tunes | 0.95 |
| Gate | 0.03 |
| β selection | 0.44 |
| Panel | 3.22 |

## January

- **Not adopted.** No January item is proposed.
- If value learning returns, it should start from:
  - a within-theorem ranking metric as the gate;
  - a frozen-trunk head, so the policy is not perturbed;

  as a separate proposal.
