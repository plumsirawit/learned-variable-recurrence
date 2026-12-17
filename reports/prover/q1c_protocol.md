# Q1c protocol: does an independently tuned GR-5M beat an independently tuned GR-2M?

Frozen 17 Dec 04:30 CET, before any Q1c run. This is a separate follow-up, requested by the owner on 17 Dec. The frozen Q1 protocol (q1_protocol.md, waves 1 and 2) is not changed, and Q1c starts only after both Q1 queues have finished.

## Why

Q1 addresses hypothesis **A**: the original GR-5M failure is an optimisation instability.

Q1 does not establish hypothesis **B**: an independently optimised GR-5M outperforms an independently optimised GR-2M. Q1 compared a tuned GR-5M (lr sweep) against GR-2M fixed at lr 3e-4. Q1c makes the comparison symmetric.

## Design

- **Same grid, same budget for both arms:** lr ∈ {5e-5, 1e-4, 2e-4, 3e-4, 5e-4} × seeds {17, 18, 19}, 30k steps. Each arm gets 15 runs.
  - Everything else is identical: warmup 1000, cosine to 0.1, bs 256, n ∈ [4, 6], `scripts/train_prover_ac2.py` stage-1 supervised.
- **GR-5M points:** taken from Q1 wave 1 (`q1_lr_GR5M_*`). The lr 3e-4 point is stage 1c (`s1c_GR5M_s*`).
- **GR-2M points:** new runs at 5e-5, 1e-4, 2e-4 and 5e-4 (`configs/prover_q1c_a.jsonl`, 12 runs). The lr 3e-4 point is stage 1c (`s1c_GR2M_s*`).
  - Stage-1c specs are identical to the new specs apart from lr and name. Both arms reuse their stage-1c point, so the reuse is symmetric.
- **Dev selection, the same rule per arm:**
  - Score = final (30k) dev greedy solve, averaged over all cells with n ≥ 7 (n7d4, n7d6, n8d4, n8d6, n10d4) and over the 3 seeds.
  - The selected lr is the argmax; ties go to the lower lr.
  - This is mechanical (`scripts/q1c_analyze.py select`).
- **Locked test:** the 500-item test cells (seed 20261218) are generated and scored by the trainer at the end of every run.
  - The analysis reads test numbers only for the selected configurations and for the matched-compute runs.
  - Test is never used for any choice.

## Two comparisons, reported separately

1. **Matched training steps:** best GR-2M at 30k vs best GR-5M at 30k. GR-5M uses 2.52× the training FLOPs here.
2. **Matched training compute:** GR-2M at its selected lr, trained for 75k steps, vs best GR-5M at 30k steps (`configs/prover_q1c_b.jsonl`, written by `select`).
   - 75k = 30k × 2.52, rounded to 1k.
   - The lr is not re-tuned for the longer schedule. This is disclosed, and it favours GR-5M slightly.

## Compute measurement

`scripts/q1c_flops.py` uses torch FlopCounterMode, forward + backward, on the exact training batch generator. It counts matmul and attention FLOPs; elementwise ops and the optimiser are excluded. Over 48 batches (seeds 17–19):

| arch | params | FLOPs per step |
|---|---|---|
| GR-2M | 1.95M | 6.65e10 |
| GR-5M | 4.94M | 1.67e11 (2.52×) |
| GR-deep-10 | 4.88M | 1.66e11 (2.50×) |

- Stage 1 has no expert iteration, so training FLOPs are the whole training compute. Evaluation is excluded.
- Dev learning curves (every 5k steps) are reported against cumulative training FLOPs, with a table and `q1c_flops.png`.

## Verdict rule (per comparison)

Let Δ_s = GR-5M − GR-2M test solve (n ≥ 7 mean) for seed s.

| condition | verdict |
|---|---|
| mean Δ > 0 and Δ_s > 0 for ≥ 2 of 3 seeds | **B supported** |
| mean Δ < 0 and Δ_s < 0 for ≥ 2 of 3 seeds | **negative scaling result**, preserved as such; no claim that scaling is solved |
| otherwise | inconclusive |

Per-cell test values and the per-lr dev table (with plateau counts) are reported for both arms.

## Disclosure

- Before freezing, the analysis script was smoke-tested on existing runs. Stand-ins replaced the missing GR-2M runs, and the output went to a scratch directory that was then deleted.
  - That smoke test printed test-split cell means for mixtures of existing stage-1c and Q1 runs.
  - Earlier (16 Dec) a log tail showed a few test fields of q1_lr_GR5M_0.0005_s17.
  - No Q1c choice depends on these: the lr selection rule and both comparisons were fixed above before any Q1c run.
- With 3 seeds, the verdict is coarse; seed-level values are always shown.

## Schedule

`/tmp/lvr-spongn/runs_prover/run_q1c.sh` (tmux `lvr-jobs:q1c`) runs the following in order:

1. Waits until both Q1 queues report "finished".
2. Runs stage A: 12 GR-2M runs, maxj 3.
3. Runs `select`.
4. Runs stage B: 3 matched-compute runs.
5. Runs `report`.

These are training jobs only, so no wall-clock-sensitive searches share the GPU.

## Stage A result and dev selection (17 Dec 12:05, automatic; `q1c_selection.json`)

Dev n≥7 score (mean over seeds 17/18/19, %):

| lr | GR-2M | GR-5M |
|---|---|---|
| 5e-5 | **51.2** | 46.8 |
| 1e-4 | 50.2 | 47.6 |
| 2e-4 | 44.4 | **49.9** |
| 3e-4 | 42.4 | 25.3 (1 plateau) |
| 5e-4 | 37.5 | 24.8 (1 plateau) |

Selected: GR-2M lr 5e-5, GR-5M lr 2e-4. Stage B (GR-2M, lr 5e-5, 75k steps, 3 seeds) started at 12:05.
Note, written before any test number was read: GR-2M's best lr is at the lower edge of the grid, so a lower lr
might be better still. This would only strengthen GR-2M, and the frozen grid is not extended.
