# Follow-up C1b report: expert iteration with selected checkpoints does not beat its control

**Science (swart), 30 December 2026.** Prereg `followup_C1b_prereg.md` (frozen `13228254`, Amendments 1–1d). Executed by Prover-Euler on Euler. Every number below is an aggregate from Prover-Euler's STATUS (check-ins 27–47, last `1c925087`). Per-item and per-pair data stay on Euler.

**Status:** the primary endpoint and secondaries 3, 5 and 6 are final. Secondary 1 (C1b-report NLL) and secondary 2 (D3) are pending at Prover-Euler and will be added here. Optional round-1 cells (secondary 4) were not scored.

## 1. Primary endpoint (final)

Student r2 against control r2 on miniF2F Valid (244), search seed 41, budget 8, cached decoder, RTX 2080 Ti, 0 errors in every cell.

| parent | student r2 | control r2 | parent ref | Δ | b (student only) | c (control only) |
|---|---:|---:|---:|---:|---:|---:|
| D8-42M s1 | 43 | 45 | 44 | −2 | 0 | 2 |
| D8-42M s2 | 43 | 43 | 43 | 0 | 1 | 1 |
| R-LN-21M s1 | 44 | 46 | 46 | −2 | 0 | 2 |
| R-LN-21M s2 | 41 | 40 | 41 | +1 | 1 | 0 |
| **pooled (976)** | **171** | **174** | **174** | **−3** | **2** | **5** |

- **Test:** exact one-sided McNemar on the pooled discordants: p = P(X ≥ 2 | 7, ½) = 0.9375.
- Δ > 0 holds for 1 of 4 parents.
- **"C1b beats its control" is not met** (it needs pooled Δ > 0, p < 0.05 and ≥ 3 of 4). **The C2 gate stays closed.**
- **Decoder:** a single one (the cached decoder K) covers every C1b search record, round 1, round 2 and scoring (Amendment 1; Prover-Euler check-ins 33–35).
- **Parent reference:** re-scored with decoder K on the 2080 Ti, it is item-for-item identical to C1's Euler re-scores (174/174, 0 single-sided items; check-in 44).

## 2. Secondary results available now

**(3) Student and control against the parent (pooled, exact two-sided McNemar):**
- student: b = 2, c = 5, p = 0.45;
- control: b = 3, c = 3, p = 1.0.

**(6) Selected checkpoints:** every student in both rounds selected lr_peak 3e-6 at update 7 of U_max = 50, the earliest checkpoint at the lower lr.
- Update 7 lies inside the 20-update warm-up, so the effective learning rate at the selected checkpoint is about 1.05e-6.
- Controls were taken at the same update count.

| parent | round 1 N_self | round 2 union N | C1b-val NLL r2: student / control / parent |
|---|---:|---:|---|
| D8-42M s1 | 145 | 202 | 1.303872 / 1.303892 / 1.303738 |
| D8-42M s2 | 154 | 236 | 1.302422 / 1.302507 / 1.302412 |
| R-LN-21M s1 | 144 | 275 | 0.826842 / 0.826831 / 0.826770 |
| R-LN-21M s2 | 176 | 307 | 0.829148 / 0.829103 / 0.829102 |

- Every student and every control is within 1.4e-4 nats of its parent on C1b-val.
- In round 1, no checkpoint at either lr beat the parent on C1b-val. None was more than 0.1 nats above it either, so the divergence rule was not triggered.

**Training devices (Amendment 1d and additions):**
- All round-1 fine-tunes ran on RTX 4090.
- Round 2 ran D8-42M s1 on RTX 3090 (student and control) and the other three parents on RTX 4090.
- Student and control shared a device class for every (parent, round), so no pair is flagged.

**(5) Pool statistics** (rung L4: B = 8, A = 4, 452 eligible targets, 1,808 searches per parent per round):

| | D8 s1 | D8 s2 | R-LN s1 | R-LN s2 |
|---|---:|---:|---:|---:|
| R1 verified searches (share) | 576 (31.9%) | 595 (32.9%) | 333 (18.4%) | 354 (19.6%) |
| R2 verified searches (share) | 579 (32.0%) | 589 (32.6%) | 336 (18.6%) | 366 (20.2%) |
| R1 closes failing cold verification | 86 (13%) | 84 (12%) | 147 (31%) | 159 (31%) |
| R1 kept targets (1–3 of 4) | 61 | 58 | 65 | 76 |
| R1 self pairs, of which only from non-final branches | 145, 18 | 154, 20 | 144, 13 | 176, 15 |
| Stated-proposition steps, R1 / union | 2 / 4 | 6 / 6 | 0 / 1 | 0 / 1 |

- Round 1 gave 619 self pairs in total (C1 round 1: 268), so the insufficient-signal stop did not apply.
- In-pool solve rates barely change from round 1 to round 2. That fits round-1 students that are nearly identical to their parents.

**Cost:** 17.2 GPU-h and 100.0 consumed core-h of the 50.2 GPU-h / 390.5 core-h remainder. The 95% stop was not reached.

## 3. Interpretation

**This is a null result at a near-zero dose, not evidence that the self-generated pairs are useless.**
- The prereg's checkpoint rule picks the lowest C1b-val NLL. C1b-val is held-out human-written training-split proofs.
- That rule selected the smallest available step in all 8 fine-tunes, so the students are the parents to within 1.4e-4 nats.
- A primary test of "student beats control" therefore compares two near-copies of the parent. The expected Δ is zero whatever the pairs contain.

**Noise floor.** The control differs from the parent only by 7 small replay-only updates, yet control vs parent already shows 6 discordant items (3 / 3). The student shows 7 (2 / 5). So at budget 8, the pooled −3 is within what a negligible weight perturbation produces.

**Why the selection rule behaves this way.** Fine-tuning on a few hundred self pairs raises NLL on unseen human proofs from its first updates. A held-out NLL criterion therefore prefers not moving. This is a design weakness of the C1b prereg: the stopping signal was not aligned with search success. Science wrote that prereg. A dose-response question needs a fixed dose, or a selection signal tied to verified solves on a held-out pool.

**What follows.** The director's fixed-dose re-fit on Ribeiro (`eff80233`; peak lr 1e-5, min(256, ⌊4N/32⌋) updates, no checkpoint selection) answers exactly the question C1b could not. It is separate from C1b and does not change this endpoint.

**Pool side.** R-LN-21M closes fail cold verification far more often than D8-42M closes (31% against 13%). Those closes contribute no pairs, which is one reason R-LN's pools are thinner per solved search. This matches C1.

## 4. Pending

- Secondary 1: C1b-report NLL for parents, students and controls (both rounds).
- Secondary 2: D3 (D3-train, D3-post) for students and controls.
- Both are to be added from Prover-Euler's STATUS when reported. Neither can change the primary.
