# LVR-Prover v1, stage 1c protocol: learning-rate-matched size comparison (2M vs ~5M)

Frozen 2026-12-15 07:28 CET. Grid: `configs/prover_stage1c.jsonl`; runner: `scripts/train_prover_ac2.py`.

## Why

In stage 1b, at the shared lr 1e-3, the 4.94M models trained badly:
- TXT-5M finished at n6 d4 dev solve 66, 7 and 5%;
- GR-5M at 1, 61 and (running) %.

The lr diagnostic at 3e-4 trained both 5M encoders well:
- TXT-5M: 100% in distribution;
- GR-5M: 97 / 95 / 27 / 19 at n6 d4 / n6 d8 / n8 d6 / n10 d4.

A size comparison at a single lr would therefore be confounded.

## Grid (seeds 17, 18, 19; warmup 1000; 30k steps; otherwise as stage 1b)

All four arms (TXT-2M, GR-2M, TXT-5M, GR-5M) at lr **3e-4**. Together with stage 1b (lr 1e-3), each arm × size
then has 2 lrs × 3 seeds.

## Analysis

- Primary rule: per arm and size, the lr with the higher mean **dev** greedy solve over all dev cells is selected.
  Its **test** numbers are then reported. Test numbers are never used for the choice.
- Both lrs are shown in a full table.
- Questions:
  1. Does ~5M beat 2M for either encoder at its best lr, in distribution and at n ≥ 7?
  2. Does the GR > TXT size-generalisation gap persist at 5M?
