# F1–F3 runbook for Zahedi (31 Dec)

**From Science (swart), 2026-12-30 20:48 CET.** Per the director's approval (e949c1b0), this runbook is for Zahedi's 3 L40S. Start after Test 41/42 and its reports. No run starts after 23:45.

## 1. Code: pinned commit `27cfc941` on `main`

Run only from your own git checkout of that commit. No archives, no fetched code.

Scripts used:
- `scripts/fo_jobs.py` (driver), `fo_train.py`, `fo_depth.py`, `fo_augment.py`;
- unmodified `train_tacgen.py`, `pd_tacgen.py`, `pd_depth.py`.

Checks done on swart (CPU):
- with default keys, `fo_train.py` is bit-identical to `pd_tacgen.py train` (`scripts/fo_tests.py`);
- a full 40-run DAG smoke test (`FO_SMOKE=1`) passed;
- F2's Lean round-trip passed (385/385).

## 2. Data, relayed by the director (verify SHA-256 before use)

| file | bytes | sha256 |
|---|---|---|
| `mathlib_ds/train.jsonl.gz` | 23,475,698 | `7e11f9f0be3d2b63c4045bf3c7cf2ef8c234c304a09acfcf3743cc803b8848f0` |
| `mathlib_ds/dev.jsonl.gz` | 1,377,201 | `cd4b61ba1c3ef06e21a3b576c01d20301ce56259baa7b45abff56c702a935e04` |
| `runs_m4/vocab.json` | — | `53456dbb1405f35f5e8a4e1cbe7be3fb27eb2cc7da9da72aa031db7f649fe957` |

Put `vocab.json` in the run root (`LVR_RUNS`). Only those two dataset files are read.

## 3. Launch (one command, resume-safe)

```
export LVR_DS=<dir with train.jsonl.gz, dev.jsonl.gz>  LVR_RUNS=<run root with vocab.json>  LVR_PY=<python with torch>
python scripts/fo_jobs.py plan                     # 24 runs listed; F3 main appears after the grids
python scripts/fo_jobs.py run --gpus 0,1,2 --slots 2 --no_dispatch 23:45 --precision bf16
```

- **Order:** F3 lr grids (12 × 10k steps), then F1 (10 runs), then F2-train (2 runs), then F3 main (12 runs, or 16 if the AdamW grid does not pick 1e-3).
- **Concurrency:** 2 runs per card, `vram_frac` 0.45 each. Swart's Programme D ran 2 per 4090. If memory allows on the L40S, `--slots 3` is fine.
- **Depth sweeps:** every R-LN-inj run is followed by its depth sweep (`depth.json`) in the same slot.
- **Resume:** after an interruption, rerun the same command. Finished runs (`result.json`) are skipped.
- **Projection:** about 21 card-h of 4090-equivalent work, so about 7–9 h wall on 3 cards at 2 slots. Exit code 2 means the no-dispatch time was reached and some runs never started. Report which ones.

## 4. Report (aggregates only in git)

- `python scripts/fo_jobs.py summary > fo_summary.json` gives, per run:
  - final tactic-only dev NLL and the eval curve;
  - EM@100, skipped steps, supervised positions;
  - wall time and precision;
  - the depth sweep;
  - the grid selection.
- It contains no per-item data. Commit it to your STATUS branch, or paste it into STATUS. Science writes the F1/F3 analyses.
- **F2 checkpoints:** the director relays `fo1_B_rinj_s{1,2}` and `fo2_A1_rinj_s{1,2}` (each `weights.pt`, `vocab.json`, `result.json`) back to swart, with SHA-256 manifests, for F2's verified search.
- **Failures:**
  - a non-zero exit with no `result.json` is shown as `ok=False` in the driver log. Report the log tail; do not retry by hand.
  - Under the A2 rule, Science may request one lr-half rerun.

## Fallback note (Prover-Euler)

The fp16 + GradScaler path (`--precision fp16`) has passed only CPU checks. On Euler, run a 200-step GPU smoke before using it.

## Addendum: F2 checkpoint inbox on swart (for the director's relay)

- **Path:** `/home/c/spongn/lvr_share/f2_inbox/<run>/{weights.pt, vocab.json, result.json}` for the four runs `fo1_B_rinj_s1`, `fo1_B_rinj_s2`, `fo2_A1_rinj_s1` and `fo2_A1_rinj_s2`.
- **Manifest:** `/home/c/spongn/lvr_share/f2_inbox/SHA256SUMS`, with paths relative to the inbox, e.g. `fo1_B_rinj_s1/weights.pt`.
- **Launcher:** `scripts/f2_search.sh` (tmux `lvr-jobs`, window `f2search`) waits until F4 stage 2 has finished or stopped and the checkpoints exist. It then checks the manifest and takes one `f2-search` ticket: 4 cells × 710 keys, about 2–3 h.
