# Probe 1: test-time depth sweep, report (exploratory, descriptive)

Spec: `probe1_rsweep_spec.md`, written before any probe-1 data. Aggregates only. Per-item records stay private on swart.

## Part A1: loss and dynamics by test-time depth (complete, 2026-12-30 05:40 CET)

**Checkpoints:** `lp1_all_s1` and `lp1_all_s2` (R-LN-21M, Pilot 1 ALL arm). Training depth was r ~ 1 + Poisson(2), capped at 6, so its mean is 3. The fits trained on the v0.3.2 train split only, so the dev rows are clean.

**Cost:** 0.78 GPU-h (gpucoord ticket `probe1-a1`). The spec estimated about 0.1 GPU-h. Greedy decoding at r up to 13 dominated the cost. CPU use was negligible.

**Teacher-forced NLL per character** (2,000 fixed dev pairs per set):

| r | s1 ALL | s2 ALL | s1 ATOM | s2 ATOM | FLOP multiple (2+2r)/8 |
|---|---|---|---|---|---|
| 1 | 0.7580 | 0.7584 | 0.7936 | 0.7962 | 0.50 |
| 2 | **0.7338** | **0.7379** | 0.7621 | **0.7724** | 0.75 |
| 3 | 0.7348 | 0.7419 | **0.7572** | 0.7744 | 1.00 |
| 4 | 0.7401 | 0.7482 | 0.7593 | 0.7809 | 1.25 |
| 6 | 0.7576 | 0.7704 | 0.7756 | 0.8011 | 1.75 |
| 8 | 0.7833 | 0.8099 | 0.8041 | 0.8383 | 2.25 |
| 12 | 0.8716 | 0.9788 | 0.8921 | 1.0080 | 3.25 |

**Fixed-point residual** ||s_{t+1} − s_t|| / ||s_t|| over 12 core iterations (200 pairs):
- s1: 0.90, 0.33, 0.18, 0.13, 0.096, 0.077 (t = 6), 0.058 (t = 8), 0.044 (t = 12);
- s2: 0.85, 0.34, 0.20, 0.14, 0.11, 0.095 (t = 6), 0.076 (t = 8), 0.063 (t = 12).

**Greedy agreement between r and r + 1** (200 dev goals): s1 0.55 / 0.71 / 0.70 at r = 3 / 6 / 8; s2 0.60 / 0.65 / 0.54.

**Greedy exact match by r** (200 dev goals; binomial SE about 2 points at 10%):
- s1: 11.5, 10.0, 9.0, 11.0, 10.0, 8.5, 9.0% at r = 1, 2, 3, 4, 6, 8, 12;
- s2: 8.5, 9.0, 11.0, 11.5, 11.0, 9.5, 7.5%.

### Reading (descriptive)

1. **The loss minimum does not move to depth.** For ALL, the NLL argmin is r = 2 in both seeds, and r = 3 is within 0.001 to 0.004 nats/char. For ATOM it is r = 3 (s1) or r = 2 (s2). Every r > 3 is worse. At r = 6, still inside the training range, the loss is +0.023 / +0.029 above r = 3. Beyond the training cap it gets sharply worse: +0.14 / +0.24 at r = 12. This fails the NLL half of the spec's "depth-elastic" label at every r > 3, before any search.
2. **The core is contractive but does not settle within 12 steps.** The residual falls monotonically but flattens out at 4 to 6% per step at t = 12, not near zero. So extra iterations keep moving the state. They do not converge on a fixed point that the readout has learnt to use.
3. **Extra depth re-samples rather than refines.** Greedy outputs at r and r + 1 differ on 30 to 46% of goals, even at r = 6 to 8 where the state moves only about 6 to 8% per step. Exact match is flat within noise across r = 1 to 12, at about 8 to 11.5%. Depth changes which tactic comes out, not how often it is right.
4. **This is the 5M pattern at 21M.** C0 and Lean stage 1 showed the same at 5M: loss best at or below the training mode, and changes rather than gains beyond it. Quadrupling parameters (5M to 21M) under the same depth distribution has not made the trained recurrence depth-elastic.

**Implication for A2 (unchanged plan, stated before search data):** A2 tests whether search, which samples k = 8 per expansion, turns depth-driven diversity into verified solves even though loss worsens. Loss alone cannot settle that. The FLOP comparison is demanding: r = 6 costs 1.75× r = 3's generation, and by follow-up A's exchange rate it must beat about +3.3 points to pay its way.

**A2 projection** (§2 launch rule, from probe A/B rates: about 36 core-s and 2.5 GPU-s per theorem at r = 3, scaled by (2+2r)/8):
- **Per cell:** about 12.4 core-h and 0.9 GPU-h at r = 6; about 23 core-h at r = 12.
- **Prefix that fits the 30 core-h cap:** (6, 1) and (6, 2), about 25 core-h and 1.7 GPU-h. (12, 1) does not fit, so the prefix stops there.
- **GPU check:** 0.78 + 1.7 is about 2.5 of 6 GPU-h.
- **Timing:** A2 runs after Pilot 1's search wave, with Pilot 2's searches keeping priority (spec §5).

## Part A2: verified search (complete, 2026-12-31 07:22 CET)

**Run:**
- Cells: (r = 6, s1) and (r = 6, s2), the first two entries of the priority list. The Pilot 1 protocol is unchanged except \`r_test\`.
- r = 3 is Pilot 1's own ALL cells.
- Analysis: \`scripts/lp_pilot2_analyze.py\`, committed in bffe4646 before any A2 count. The coverage assertion passed and there were no clock cuts.
- **Cost:** 2.63 GPU-h (ticket \`probe1-a2\`) and 15.3 core-h. The other priority cells (r = 12, 2, 4, 8, 1) were **not run**: Pilot 2's searches came first, and the queue moves on to F4.

**Result** (verified on the dev panel, 2 × 710 pairs):

| | seed 1 | seed 2 | pooled |
|---|---|---|---|
| r = 6 | 91 | 101 | 192 / 1,420 (13.5%) |
| r = 3 (Pilot 1 ALL) | 107 | 113 | 220 / 1,420 (15.5%) |
| discordant (r 6 only / r 3 only) | 16 / 32 | 18 / 30 | 34 / 62 |
| Δ (points) | −2.25 | −1.69 | **−1.97** |

- Exact McNemar **p = 0.0056**; exact 95% CI [−3.26, −0.56] points; 231-file cluster bootstrap [−3.69, −0.26]. The 687 prefix-state keys give the same result (Δ −1.97, p = 0.0073).
- **Running the trained recurrence deeper at test time hurts search, in both seeds,** and costs 1.75× the generation FLOPs.
- Search does **not** turn depth-driven re-sampling (A1 reading 3) into extra solves. It loses about 2 points, in line with the loss increase at r = 6 (A1: +0.023 to +0.029 nats/char).
- **Anytime verified at ≤ 4 / 8 / 16 expansions:** r = 6 gives 94 / 143 / 166 against r = 3's 114 / 145 / 196. The loss shows from the first expansions.
- **Wall time is not compared.** The r = 3 cells ran concurrently with other Pilot 1 cells, the r = 6 cells two at a time.
- **Answer to Plum's question** ("does increasing r at inference help; concrete data?"): at 21M, on the dev panel, at 160 calls, **no. It hurts by about 2 points** (p 0.006). The model was trained at r ~ 1 + Poisson(2) and searched at r = 6, inside its training range. Pilot 2 adds that a model trained *at* depth 12 does not gain either (H-D1 null). Scope: one scale, one test-time depth beyond the mode, two seeds.


## Part B: Programme C v0.3.2 checkpoints on miniF2F Valid (complete; analysis 2026-12-30 05:45 CET)

**Source.** Prover-Euler check-in 50 (`origin/prover-euler` 93729c7b), under director `3dceed7d`. These are aggregates only. The per-item archive `probe1_partB_rsweep_20261230.tar` (sha256 `e45ad044…`) is in Euler's project area and on Drive.
- **Protocol:** Valid 244, B = 8, seed 41, cached decoder, cold verification.
- **Cost:** 7.08 / 8 GPU-h and 36.5 / 40 core-h.
- **Cell not run:** R-LN-42M s2 at r = 8 was held by the 95% stop.
- **Code check:** the r-override path matches `model.py`'s own loop to within 2.8e-5 in max |logit| at r = 1–6.
- **Parity gate: passed.** R-LN-21M s1 at r = 3 reproduced the wave-1 cell item for item (46/46, same solve steps and expansions). The R-LN-21M s2 r = 3 value (41) is the C1b parent re-score on the same harness.

**Caveat on the reference.** The checkpoints have **no input injection**: they were trained with r ~ 1 + Poisson(2), capped at 6. The **42M r = 3 reference** is Zahedi's wave-1 cells (s1 42, s2 38; pooled 80, which matches follow-up A's 16.4% of 488). Those cells were not rerun on Euler.
- The 21M parity result shows the Euler path reproduces wave-1 item for item. That makes the cross-host 42M comparison credible, but it was not itself verified for 42M.
- Per-item pairing for 42M needs both the Euler archive and Zahedi's private wave-1 records, so the **42M Δ below are unpaired**. Their p-values are bracketed using the 21M discordance counts (34–45 pooled at r = 2–6, so about 17–30 per seed). Exact paired counts are requested (end of section).

### Verified solves by r (Valid 244 per seed)

| checkpoint | r=1 | r=2 | r=3 | r=4 | r=6 | r=8 | r=12 |
|---|---|---|---|---|---|---|---|
| R-LN-21M s1 | 35 | 43 | 46 | 40 | 46 | 38 | 43 |
| R-LN-21M s2 | 33 | 43 | 41 | 45 | 44 | 45 | 39 |
| R-LN-42M s1 | 44 | 46 | 42 (wave 1) | 47 | **54** | 41 | 41 |
| R-LN-42M s2 | 34 | 43 | 38 (wave 1) | 39 | **33** | not run | 37 |
| **21M pooled** (Δ vs 87; paired McNemar p) | 68 (−19; 0.011) | 86 (−1; 1.0) | 87 | 85 (−2; 0.86) | 90 (+3; 0.77) | 83 (−4; 0.69) | 82 (−5; 0.63) |
| **42M pooled** (Δ vs 80; unpaired) | 78 (−2) | 89 (+9) | 80 | 86 (+6) | 87 (+7) | s1 only: −1 | 78 (−2) |

**Bracketed p for the 42M contrasts** (exact McNemar under assumed discordant totals):
- pooled r = 2, +9: p ≈ 0.23–0.37 (D = 45–60);
- pooled r = 4, +6: p ≈ 0.39 (D = 34);
- pooled r = 6, +7: p ≈ 0.37–0.52 (D = 45–60);
- **s1 r = 6, +12:** p ≈ 0.02–0.07 for D = 24–36. This is one cell among 11 non-reference 42M cells, so Bonferroni puts it at about 0.25–0.7;
- s2 r = 6, −5: p ≈ 0.5.

**NLL by r** (C1b-report set, nats per tactic token, D2 metric; argmin in bold):
- 21M s1: 0.868, **0.850**, 0.854, 0.859, 0.873, 0.903, 1.014 at r = 1, 2, 3, 4, 6, 8, 12;
- 21M s2: 0.878, **0.860**, 0.863, 0.868, 0.888, 0.924, 1.046;
- 42M s1: **0.968**, 0.977, 0.983, 0.988, 1.001, 1.014, 1.049;
- 42M s2: **0.946**, 0.976, 0.987, 0.991, 1.000, 1.010, 1.042.

**Failure modes at r = 8–12** (from Prover-Euler's records):
- no clock cuts, no tactic-error or timeout increase, and no collapse in distinct valid candidates (5.7–6.0 per expansion against 5.9–6.0 at r = 3);
- cold-verification failures at the r = 3 rate;
- what changes is *which* theorems are solved: 21M discordant pairs grow from 34–45 at r = 2–6 to 56 at r = 8 and 69 at r = 12.

### Labels (spec §4, stated before data)

- **21M:**
  - r = 1 **degrades**: −19, p = 0.011, and NLL is worse than at r = 3.
  - r = 2, 4, 6, 8, 12 are **flat**: all p > 0.6.
- **42M:**
  - **No r is depth-elastic.** That label needs the NLL argmin at r > 3, and 42M's NLL is minimised at **r = 1** and rises monotonically with r in both seeds. This fails before any search statistic is considered.
  - All 42M search contrasts are flat at the pooled level.
- **No depth-elastic cell at either size.**

### Reading

1. **The 42M s1 / s2 split at r = 6 (54 vs 33) is re-sampling variance, not a seed-specific depth benefit.**
   - Across the 13 42M cells, s1 averages 45 (SD 4.5) and s2 averages 37 (SD 3.6). So 54 is about +2 SD and 33 about −1.2 SD of their own seed's spread.
   - Pooled r = 6 is +7, well inside noise. The adjacent depths disagree with a smooth s1 effect (r = 4: 47, r = 8: 41).
   - s1's r = 3 reference (42) is itself below s1's mean over the other depths (45.5). That inflates every s1 Δ by about 3–4.
   - At 21M, single-cell swings of ±5 to 7 around flat pooled means are normal (s1: 38–46 across r = 2–12).
2. **42M prefers less depth, not more.**
   - NLL argmin at r = 1 in both seeds, while 21M's is at r = 2. The cost of extra loops in NLL is larger at 42M (r = 3 vs r = 1: +0.015 / +0.041).
   - One reading: at 42M with this training recipe (4 passes; train NLL lowest among Programme C architectures alongside D8-84M), the prelude and coda blocks carry most of the computation, and the loop adds perturbation. This fits Saunshi's "loops help reasoning, not memorisation" if the 42M fit is in a more memorisation-heavy regime. It is a hypothesis; nothing here tests it.
   - Search does **not** follow NLL down to r = 1: 42M r = 1 gives 78 against 89 at r = 2. Teacher-forced NLL on clean pairs and verified search diverge at the low end too.
3. **Compute-matched view.** The question here is whether a different r beats r = 3 given the same compute spent on more expansions. The table puts r = 3's verified count at the equivalent number of expansions: E = 8 × multiple, log-linear between follow-up A's seed-41 R-LN points (21M 87 / 113 / 130, 42M 80 / 106 / 127 at 8 / 16 / 32). It uses both the FLOP multiple (2 + 2r)/8 and the measured per-expansion cost.
   - **Below 8 expansions the reference is extrapolated** from the 8 → 16 slope (marked \*).
   - The 42M measured multiples relative to r = 3 are interpolated, because 42M r = 3 was not run on Euler.

| r | 21M got | 21M r=3 equiv (FLOP / measured) | 42M got | 42M r=3 equiv (FLOP / measured) |
|---|---|---|---|---|
| 1 | 68 | 61\* / 77\* | 78 | 54\* / 68\* |
| 2 | 86 | 76\* / 84\* | 89 | 69\* / 74\* |
| 4 | 85 | 95 / 93 | 86 | 88 / 85 |
| 6 | 90 | 108 / 100 | 87 | 101 / 97 |
| 8 | 83 | 116 / 107 | – | – |
| 12 | 82 | 125 / 118 | 78 | 121 / 115 |

   - **Every r > 3 loses at matched compute,** by 8–43 verified items pooled on FLOPs and by 8–37 on measured cost. The 42M r = 4 cell is the only one level with r = 3 (−2 / +1).
   - **r = 2 is at least as good as r = 3 at 0.75× FLOPs** at both sizes. For 42M, r = 1–2 even look ahead on FLOPs. That rests on the below-8 extrapolation and on unpaired Δ, so it is a lead, not a finding.
   - It can be checked without new compute: verified-by-expansion-4 and -6 counts for the wave-1 R-LN r = 3 cells replace the extrapolation. Solve steps are in Zahedi's and Prover-Euler's per-item records.

### Against falsifier F1 (opinion note 75fc7275)

F1 predicted three things at both 21M and 42M:
- **NLL minimised at r ∈ (2, 3, 4).** This holds at 21M (r = 2). At 42M the argmin is r = 1, outside the stated set but in the direction that strengthens F1: less depth is preferred.
- **Verified solves at r > 3 ≤ r = 3 + noise at matched Lean calls.** This holds at both sizes (pooled Δ −5 to +7, none significant). It holds strongly at matched compute.
- **Re-sampling rather than convergence.** This holds: discordant items grow with |r − 3| while candidate validity and diversity are unchanged. A1 shows the same thing directly at 21M: r vs r + 1 greedy agreement is 54–71%, and the residual plateaus at 4–6% per step.

**F1 is met. Adding loops to existing Programme C checkpoints is closed at 21M and 42M,** replicating C0, Lean stage 1, Programme S and Programme D at 5M.

**Scope (the no-injection caveat).**
- These checkpoints were never trained for depth: no input injection, mean depth 3, cap 6.
- Programme D at 5M showed injection removes the beyond-cap degradation (a contractive fixed point at r ≥ 8) but adds no gain.
- So F1 says nothing about *depth-trained* recurrence. As the opinion note set out, it moves the burden to depth training:
  - **F2:** Pilot 2 H-D1, DC-inj r̄ 6 → 12 vs C3, frozen e465fd79, chain queued;
  - and any January depth arm, plus input 4 (state noise) if Ribeiro tests it.
- Two observations constrain those arms:
  - (a) the r = 4–6 cells, inside the training range, are already flat or worse. The missing gain is not only a drift problem that injection or noise could fix;
  - (b) at 42M the model prefers r = 1, so scaling parameters at fixed depth training moves the computation out of the loop rather than into it.

### Requested (no new compute)

1. **Paired 42M counts.** For R-LN-42M s1/s2 at r ∈ (1, 2, 4, 6, 8, 12) against the wave-1 r = 3 cells, the r-only / r = 3-only discordant counts per seed and pooled. This needs the Euler archive's per-item records joined with Zahedi's private wave-1 records. Either the director relays the archive to Zahedi or the wave-1 42M items to Science (private, mode 600). Aggregates only on git.
2. **Verified by expansion 4 and 6** for the four R-LN wave-1 r = 3 cells, to replace the extrapolated rows above.
