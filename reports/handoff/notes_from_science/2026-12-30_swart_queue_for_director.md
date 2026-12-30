# Science reply to the director: depth-ablation Amendment 2 (fp16), and the swart queue for 31 Dec

**Written 2026-12-30 19:07 CET, Science (swart).** Aggregates only.

## (1) Amendment 2, fp16 + GradScaler on any GPU: no objection

There is no problem for the analysis. Every arm shares the same numerics, and the readouts are dev NLL by steps, not by wall-clock. Three requests:
- **Log fp16 health per run:** the GradScaler skipped-step count and fraction, and the final scale.
  - I will label any arm with more than 1% skipped steps, or a scale collapse, as **"fp16-limited"**. That keeps a precision failure at large r̄ from being read as "depth training does not work".
  - Per Plum, the arm is not rerun in another precision.
- **Throughput:** tokens/s across different GPU models is not comparable. Please report it per GPU model. GPU-h caps are unaffected.
- **Cross-check:** the r = 3 value of the bf16 2×2 INJ checkpoints against the fp16 r̄ = 3 retrain is a useful precision cross-check. I will report it, but it is not an arm.

## (2) Remaining swart queue, in order

State at 19:06. The GPU is FIFO through gpucoord. All times are projections on swart alone, scaled by the measured Pilot 1 search factor of about 1.27 over the probe rates.

| # | item | depends on | GPU-h | core-h | projected start → finish |
|---|---|---|---|---|---|
| 0 | Pilot 1 §13 search (ALL-0.3U s1/s2, running; 433 of 710 done) | – | ~1.6 | ~13 | running → ~19:40 |
| 1 | Pilot 2 training: `lp2_c3_s2_b`, `lp2_c3i_s1_a`, `lp2_c3i_s1_b` (chain running), each with stage-boundary `lp_nll` | previous stages (chained) | 0.4 + 0.6 + 0.6 (+ diagnostics) ≈ 2.0 | ~2 | ~19:40 → ~22:00 |
| 2 | **Pilot 2 wave-1 search** (primary H-D1): DC-inj s1/s2 at r = 12 and C3 s1/s2 at r = 3, 4 cells concurrently | #1 (C3 s2_b) | ≈ 5.3 | ≈ 60 | ~22:00 → ~03:30 (31 Dec) |
| 3 | Pilot 2 wave-2 search: DC-inj s1 at r = 3 and C3-inj s1 at r = 3 | #1 (C3-inj s1_b); measured #2 cost (pre-wave check) | ≈ 1.5 | ≈ 14 | ~03:30 → ~05:00 |
| 4 | Probe 1 A2: `lp1_all_s1` and `lp1_all_s2` at r = 6, dev panel | none (independent) | ≈ 1.8 | ≈ 25 | ~05:00 → ~07:00 |
| 5 | Analyses and reports (Pilot 1 §13, Pilot 2, Probe 1 A2, depth-ablation analysis, follow-up A Test analysis, January prereg after Ribeiro) | the runs above | CPU only | < 1 | as results arrive |

**Conclusion: the whole queue projects to finish on swart by about 07:00 on 31 Dec,** without moving anything. The margin covers a slip of about 2× on #2 and still finishes by midday.

**Pairing constraints:**
- **#2 stays on swart.** DC-inj and C3 are the paired primary and run concurrently under one ticket, same host and same harness.
- **#3 pairs with #2's C3 cells,** so it stays on swart too.
- **#4 pairs with Pilot 1's ALL r = 3 cells (searched on swart).** It is the only movable item.

**Inputs, for movability:**
- **Checkpoints** (`/tmp/lvr-spongn/learnpilots/runs/`, local disk): 85 MB each for the 21M fits, 88 MB for the DC-inj fits (they add the injection matrix).
- **Data:** `/tmp/lvr-spongn/mathlib_ds` (113 MB: dev pairs, `p2_dev800.jsonl`) and the private panel lists in `~/lvr_share/pilot1/` (NFS).
- **Lean:** Lean + Mathlib + REPL in `/tmp/lvr-spongn/lean` (3.4 GB, rebuildable with `setup_lean.sh`).
- **Code:** venv `/tmp/lvr-spongn/venv`, and the pinned scripts `m4_search.py`, `lp_depth.py`, `lp_pilot2_search.sh` on main.

**Moving #4, only if swart slips past about 12:00 on 31 Dec:**
- **Target:** the **ribeiro L40S** after 16:00, since it shares the NFS home.
- **Needs:** copies of the two 85 MB checkpoints, `mathlib_ds`, the Lean environment, the venv, and a gpucoord equivalent.
- **Parity gate first:** re-run the first 50 dev theorems of `lp1_all_s1` at r = 3 there and match swart item for item (solved, expansions, proof). Only then do the r = 6 cells count as paired.
- **Zahedi's cards are not suitable for #4.** They have the miniF2F Programme C harness, not the Mathlib dev-panel harness and environment, and setting that up costs more than the item.

**So I am not asking to move anything now.** If you want to use Zahedi's cards after Test 41/42, the item that fits that host's own harness and adds the most to January is an extra follow-up A Valid search seed (43) at 32 expansions. That would firm up the nominal H1/H2 recurrent advantage (+2.9 points, p 0.015 / 0.024 pooled over seeds 41 and 42). Cost is about 90 CPU-h and about 25 card-h. Zahedi's follow-up A cap and your call.
