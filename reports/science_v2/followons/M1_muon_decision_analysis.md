# M1 Muon decision check

**Final, 1 January 2027. Muon passes all three adoption criteria.** I recommend Muon at peak learning rate **0.01** on two-dimensional block matrices with auxiliary AdamW at **0.0003** on the other parameters, using cosine decay. Plum decides adoption.

Muon verified 257 of 1,420 dev pairs and retuned AdamW verified 248. The pooled difference was **+0.63 percentage points** (conditional exact 95% interval **[−0.76, +1.99]**, two-sided exact McNemar **p = 0.4069**). The interval clears the −1.5-point margin and includes zero. The evidence supports non-inferiority. It does not establish a search improvement. No benchmark items were used.

The [decision rules](M1_muon_decision_spec.md) were frozen at `0815ec32` and [approved](../../handoff/notes_from_director/2026-12-31_m1_approval_and_swart_transition.md) at `a56188ab`. NLL is measured in nats per character, with lower values better. Verified search differences are in percentage points, with positive values favoring Muon.

## A1 · Complete the missing D4 comparison

The fresh 30,000-update D4 Muon run at learning rate 0.01 with warmdown and seed 1 reached **0.5937**. The matching AdamW result was 0.6153, a difference of **−0.0216**. The interrupted Zahedi run contributed no observations to this endpoint.

| Muon minus AdamW | Cosine, seed 1 | Cosine, seed 2 | Warmdown, seed 1 | Warmdown, seed 2 | F3 rule |
|---|---:|---:|---:|---:|---|
| R-LN-inj | −0.01938 | −0.02383 | −0.02233 | −0.02152 | Helps |
| D4 | −0.0195 | −0.0204 | −0.0216 | −0.0223 | Helps |

All four D4 differences are strictly below −0.005. Reapplying [the F3 verdict script](../../../scripts/f3_verdict.py) to the 15 [previous endpoints](F3_analysis.md) and A1 also gives “helps” for warmdown in D4 alone. Warmdown fails the joint rule because the R-LN-inj comparison shows no detectable difference.

## A2 · Check the lower learning rate

At 10,000 updates with seed 1 and cosine, reducing the learning rate to 0.005 increased NLL in both architectures. **A2 retains 0.01.** B0 independently selected the same rate.

| Model | Muon 0.005 on swart | Muon 0.01 on Zahedi | Difference |
|---|---:|---:|---:|
| R-LN-inj | 0.6349 | 0.6179 | +0.0170 |
| D4 | 0.6389 | 0.6361 | +0.0028 |

A1 and A2 ran on swart with unchanged revision 4 spec and command builders (`692bade2`), L40S, bf16, the F3 vocabulary and matching train and dev hashes. A bounded launcher handled the midnight crossing and the extra grid values. All three fits completed with finite logged losses and zero skipped steps. The comparison across hosts uses the same card type and precision. Part A used 1.1579 GPU-hours and 2.458 core-hours, excluding engineering checks.

## B · ATOM-4p at 21M

The original and updated default AdamW trainers produced identical saved tensors after two full-width CPU updates at seed 1 with shortened evaluation. A reduced CPU test also checked explicit AdamW, the bf16 Muon forward pass and the optimizer partition. A one-item CPU shard exercised cold verification under the 96 GiB memory limit. The preflight is excluded from scoring.

### B0 · Symmetric learning-rate grid

All six seed-1 fits completed 4,000 updates with cosine decay over 4,000 steps. Selection used final dev NLL on the same fixed ALL sample. Muon applied to the block matrices, with AdamW at 0.0003 on the remaining parameters.

| Optimizer | Low rate · NLL | Middle rate · NLL | High rate · NLL | Selected rate |
|---|---:|---:|---:|---:|
| Muon | 0.005 · 1.0491 | 0.01 · 1.0406 | 0.02 · 1.0643 | **0.01** |
| AdamW | 0.00015 · 1.1375 | 0.0003 · 1.1044 | 0.0006 · 1.0754 | **0.0006** |

Muon’s winner agrees with A2. AdamW selected the high edge of its grid. The best grid endpoints differ by −0.0348 nats per character. This short-horizon comparison selects rates only.

### B1 and B1′ · Two seeds per optimizer

AdamW selected 0.0006, triggering B1′. The existing Pilot 1 controls used 0.0003, so both AdamW seeds were retrained. All four 21,288,064-parameter fits completed the same 17,944-update ATOM-4p recipe with batch size 64, 1,000 warm-up steps, cosine decay, four sorted microbatches and mean training depth 3. All four final checkpoints loaded with finite tensors and evaluation depth 3.

| Seed | Muon 0.01 | AdamW 0.0006 | Muon minus AdamW |
|---|---:|---:|---:|
| 1 | 0.9942 | 1.0605 | −0.0663 |
| 2 | 0.9984 | 1.0616 | −0.0632 |

**The descriptive 21M NLL check passes.** Muon lowered final dev NLL in both seeds.

Through B1′ the training tickets used 4.6402 GPU-hours and 9.394 core-hours, excluding CPU preflight. The original 6 GPU-hour and 30 core-hour caps would have left an estimated 1.3 GPU-hours for four search cells. After B0 triggered B1′ and before B2 began, the director [amended the total limits](../../handoff/notes_from_director/2027-01-01_m1_cap_amendment.md) to **10 GPU-hours and 55 core-hours** (`ce227d67`). Prior usage counts against these totals. The amendment leaves all selection and decision rules unchanged.

### B2 · Verified search

The four new cells completed on swart at 06:52 CET on 1 January. Each had 710 distinct dev keys, the same 23 prefix fallbacks as Pilot 1 and no duplicates. Pairing by key and training seed gives 1,420 pairs across 231 files. The two original Pilot 1 controls were excluded because B0 selected a different AdamW rate.

| Training seed | Pairs | Muon verified | AdamW verified | Muon only | AdamW only | Difference (points) |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 710 | 126 | 130 | 21 | 25 | −0.56 |
| 2 | 710 | 131 | 118 | 30 | 17 | +1.83 |
| **Pooled** | **1,420** | **257** | **248** | **51** | **42** | **+0.63** |

Both verified 206 pairs and neither verified 1,121. The directions differed by seed. The frozen decision uses the pooled difference. One candidate proof in each cell failed cold verification and was excluded. No unsolved search hit the Pilot 1 clock-cut flag.

All cells used the swart `m4_search` S3 harness on Lean 4.37.0-rc2 and Mathlib `0c200c9b`, with prefix states, KV decoding, k = 8, 160 calls, 600 seconds, sample seed 11 and test depth 3. Each cell ran five shards in a 96 GiB systemd unit with a fresh REPL per file. These are internal paired results. They cannot be directly compared with driver-v2 counts.

The [Pilot 2 statistics](../../../scripts/lp_pilot2_analyze.py) condition on 93 discordant pairs. Transforming the exact binomial confidence limits for 51 of 93 by `100 × 93 × (2p − 1) / 1420` gives the interval above. An independent recount and SciPy exact binomial calculation agreed. A supplementary 4,000-resample file bootstrap gave [−0.80, +2.06] points.

## Frozen decision and limits

| Requirement | Observed | Verdict |
|---|---|---|
| A1, all four D4 differences below −0.005 | Least favorable difference −0.0195 | Pass |
| B2, pooled difference ≥ 0 and lower bound > −1.5 points | +0.6338 and −0.7630 points | Pass |
| No search harm, defined as a negative difference with p < 0.05 | Positive difference, p = 0.4069 | Pass |

The 5M and 21M checks do not establish the effect on longer production runs. Eagle's separate d = 2048 shakedown (`prover-euler` check-in 69, `4e1dc8e4`) supports the same 0.01 peak with auxiliary AdamW at 0.0003. Its 1,000-step NLL results are outside the M1 search gate. The 0.0006 AdamW rate was the comparator selected at 21M.

All five `gpucoord` tickets exited successfully. Training used 4.6402 GPU-hours and search used 2.4085, totaling **7.0487 of 10 GPU-hours**. The training and search services consumed **31.47 core-hours**. Charging the full extra hour reserved for preflight, orchestration and analysis brings the conservative total to **32.48 of 55 core-hours**. Peak memory per search cell was at most 37.5 GiB. The GPU lock was released.
