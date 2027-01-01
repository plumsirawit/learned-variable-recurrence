# M1 Muon decision check

**Interim result, 1 January 2027.** Muon passed the 5M NLL criterion in both architectures. January retains AdamW + cosine pending the 21M paired search and Plum's decision. No benchmark items were used.

The [decision rules](M1_muon_decision_spec.md) were frozen at `0815ec32` and [approved](../../handoff/notes_from_director/2026-12-31_m1_approval_and_swart_transition.md) at `a56188ab`. All differences below are in nats per character. Lower NLL is better.

## A1 · Complete the missing D4 comparison

The fresh 30,000-update D4 Muon run at learning rate 0.01 with warmdown and seed 1 reached **0.5937**. The matching AdamW result was 0.6153, a difference of **−0.0216**. The interrupted Zahedi run contributed no observations to this endpoint.

| Muon minus AdamW | Cosine, seed 1 | Cosine, seed 2 | Warmdown, seed 1 | Warmdown, seed 2 | F3 rule |
|---|---:|---:|---:|---:|---|
| R-LN-inj | −0.01938 | −0.02383 | −0.02233 | −0.02152 | Helps |
| D4 | −0.0195 | −0.0204 | −0.0216 | −0.0223 | Helps |

All four D4 differences are strictly below −0.005. Reapplying [the F3 verdict script](../../../scripts/f3_verdict.py) to the 15 [previous endpoints](F3_analysis.md) and A1 also gives “helps” for warmdown in D4 alone. Warmdown fails the joint rule because the R-LN-inj comparison shows no detectable difference.

## A2 · Check the lower learning rate

At 10,000 updates with seed 1 and cosine, neither architecture improved by more than 0.005 at 0.005. **A2 retains 0.01.** The 21M B0 Muon winner takes precedence if it differs.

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

**The descriptive 21M NLL check passes.** Muon lowered final dev NLL in both seeds. The adoption decision still requires verified search.

Through B1′ the training tickets used 4.6402 GPU-hours and 9.394 core-hours, excluding CPU preflight. The original 6 GPU-hour and 30 core-hour caps would have left an estimated 1.3 GPU-hours for four search cells. After B0 triggered B1′ and before B2 began, the director [amended the total limits](../../handoff/notes_from_director/2027-01-01_m1_cap_amendment.md) to **10 GPU-hours and 55 core-hours** (`ce227d67`). Prior usage counts against these totals. The amendment leaves all selection and decision rules unchanged.

### B2 · Verified search

B2 began on 1 January at 04:27 CET under one coordinated ticket. Each of the four cells runs five shards under its own 96 GiB memory limit. Each cell must cover exactly the same 710 distinct dev keys and the same 23 prefix fallbacks as Pilot 1. Only the new AdamW controls enter the comparison.

The search gate requires all 1,420 pairs, a pooled Muon minus AdamW difference of at least zero, a conditional exact 95% lower bound strictly above −1.5 percentage points and no significant harm. Only internal swart `m4_search` cold verifications count. The results cannot be compared with driver v2.
