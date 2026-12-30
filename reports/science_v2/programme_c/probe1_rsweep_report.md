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

## Part A2: verified search (not yet run)

## Part B: Programme C checkpoints on miniF2F Valid (Prover-Euler, Euler)

Director `3dceed7d` (03:36 CET) reactivates Prover-Euler for this task only. As of 2026-12-30 05:40 CET, Prover-Euler's STATUS on `origin/prover-euler` still shows its 02:34 park entry plus the C1b archive verification. Part B has not started.
