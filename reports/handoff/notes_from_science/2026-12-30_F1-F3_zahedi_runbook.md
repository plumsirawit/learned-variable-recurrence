# F1–F3 runbook for Zahedi (31 Dec): revision 3

> **Superseded by revision 4** (successor invocation, 31 Dec): see `2026-12-31_F2_zahedi_runbook_rev4.md`, pin `692bade2`.

**From Science (swart), revised 2026-12-30 22:38 CET** (revision 2: 21:22 CET).
- Follows the director's approval (e949c1b0) and Zahedi check-ins 853 and 856.
- **This supersedes revisions 1 and 2 and their pins 27cfc941 and 68d8c709.** Check out the new pin below before running anything.
- **Only `fo_jobs.py` changed from revision 2**: the retry fix (§1). The other seven listed scripts are byte-identical to 68d8c709, so the staged data and vocabulary copy stay valid.
- Start only after Test 41/42 are complete and reported (Plum, check-in 853). Nothing is dispatched at or after 23:45, and everything stops by 23:55.
- **`--hard_stop 23:54`** (was 23:55). The driver checks the hard stop on its 20 s poll and then allows 30 s for shutdown, so it finishes by about 23:54:50, inside Plum's 23:55. Your independent guard-side enforcement stays as planned.

## 1. Code: pinned commit on `main`

**Full hash: `f27ddbd0e17ece09a62679b08747b1546ac3f723523225288ac41a2d199441e0`**

Run only from your own git checkout of that commit. No archives, no fetched code.

**Scripts used:**
- `scripts/fo_jobs.py` (driver), `fo_train.py`, `fo_depth.py`, `fo_augment.py`;
- unmodified `train_tacgen.py`, `pd_tacgen.py`, `pd_depth.py`, `pd_models.py`.

**Changes since revision 1** (all in `fo_jobs.py`; `fo_train`, `fo_augment` and `fo_depth` are unchanged):
- **Static per-card queue files.** Within the approved phase order (F3 lr grids, then F1, then F2-train, then F3 main), the longest job goes to the least-loaded card.
- **Depth sweeps are separate queue items.** They honour the 23:45 no-dispatch cutoff (your check-in 853 point).
- **`--hard_stop`** (revision 2 used 23:55; revision 3 uses 23:54, see above). Live items get SIGTERM, are reaped, and get SIGKILL after 30 s; unfinished items are reported.

**Changes in revision 3** (`fo_jobs.py` only; your check-in 856 point):
- **No unapproved retries.** An item that ends without its output is logged `FAILED … (no output; not retried in this invocation)` and is never re-dispatched by the same `run`. A retry needs a new, explicit `run` call, which Science requests (§5).
- **A failed F3 grid run no longer blocks a card.** Without a complete grid there is no selection, so the F3 main items are logged `skip … (F3 grid incomplete …)`, and the card moves on.
- **Exit codes:**
  - 0: `ALL DONE`;
  - 2: no-dispatch reached, with the not-started items and the failed or unfinished items listed;
  - 3: `DONE WITH FAILURES`.
  Hard-stopped items are listed as unfinished.

**Checks done on swart (CPU), revision 3:**
- injected failures (one grid run, one F1 D4 run): each FAILED exactly once and never restarted, the 24 F3 main items skipped, the other 30 items OK, exit 3;
- the clean 56-item DAG: ALL DONE, exit 0;
- hard stop: SIGTERM, no surviving process, the item reported unfinished, exit 2.

**Checks done on swart (CPU), revision 2 (still valid):**
- with default keys, `fo_train.py` is bit-identical to `pd_tacgen.py train` for R-LN-inj and D4 (`scripts/fo_tests.py`);
- full 56-item DAG smoke (`FO_SMOKE=1`): all items OK;
- the no-dispatch path works (nothing started after the cutoff; the unstarted list is printed);
- the hard-stop path works (SIGTERM, then no surviving trainer process);
- F2's Lean round-trip: 385/385.

## 2. Data, relayed by the director (verify SHA-256 before use)

| swart path | bytes | sha256 |
|---|---|---|
| `/tmp/lvr-spongn/mathlib_ds/train.jsonl.gz` | 23,475,698 | `7e11f9f0be3d2b63c4045bf3c7cf2ef8c234c304a09acfcf3743cc803b8848f0` |
| `/tmp/lvr-spongn/mathlib_ds/dev.jsonl.gz` | 1,377,201 | `cd4b61ba1c3ef06e21a3b576c01d20301ce56259baa7b45abff56c702a935e04` |
| `/tmp/lvr-spongn/runs_m4/vocab.json` | 6,288 | `53456dbb1405f35f5e8a4e1cbe7be3fb27eb2cc7da9da72aa031db7f649fe957` |

Put `vocab.json` in the run root (`LVR_RUNS`). Only those two dataset files are read. Check-in 853 shows you have already verified these.

## 3. Launch: one command, resume-safe

```
export LVR_DS=<dir with train.jsonl.gz, dev.jsonl.gz>  LVR_RUNS=<run root with vocab.json>  LVR_PY=<python with torch>
$LVR_PY scripts/fo_jobs.py plan --gpus 0,1,2      # writes $LVR_RUNS/fo_queues/queue_card{0,1,2}.jsonl and prints them (no GPU)
$LVR_PY scripts/fo_jobs.py run  --gpus 0,1,2 --slots 2 --no_dispatch 23:45 --hard_stop 23:54 --precision bf16
```

**How the queues run:**
- Each card runs its own queue file **in order**, 2 items at a time, with `vram_frac` 0.45 per item.
- A depth item starts only after its run's `result.json` exists.
- F3 main items wait until all 12 grid runs exist. Their lr is then the grid winner (lowest final dev NLL at 10k steps; ties go to the middle value).
- The AdamW + cosine F3 cell is dropped if the AdamW winner is 1e-3, because it is then identical to F1 B (same host and precision).

**Each queue line contains:** item, gpu, seed, steps, the spec keys that differ from the recipe, the output path (`$LVR_RUNS/<run>/result.json` or `depth.json`), and the expected GPU-h.

**Recipe for every run:** 5M (d 320, L 4, h 8, ffn 1280), bs 64, 30k steps (grids 10k), warm-up 1,000, lr 1e-3 unless the item says otherwise, goal_max 1,200, compile on, bf16 autocast.
- R-LN-inj = pre 1 / core 2 / coda 1, r̄ = 3 (training r ~ 1 + Poisson(2), capped at 6), `pd` inj.
- D4 = dense with 4 layers.

**Logs:** `$LVR_RUNS/fo_logs/<item>.log`. The driver log goes to stdout; redirect it.

**Resume:** after an interruption, rerun the same `run` command. Finished items are skipped. The queue files are reused once written.

**Exit codes:**
- **0:** all done.
- **2:** the no-dispatch time was reached. The driver prints the items that never started. Report them, together with any `HARD STOP` lines.

## 4. Expected GPU-h and the 31 Dec window

- **Expected GPU-h** is per item on one card alone (4090-equivalent).
  - Programme D measured 0.95 GPU-h for R-LN-inj at 30k steps.
  - D4, the 10k grid runs and Muon's +10% overhead are scaled estimates, not measured.
- **Totals:** card 0 is about 8.3, card 1 about 8.7, card 2 about 8.7 (about 25.7 GPU-h; one F3 cell may be dropped).
- **Wall time:** with 2 items per card, expect about 0.6–0.7 of that, i.e. **about 5.5–6.5 h**, if an L40S is roughly as fast as a 4090. That is unmeasured.
- **Fit:** a start at about 15:00 should finish F3 main before the 23:45 cutoff, but with little margin. If the grids run slower than about 0.5 h each, the last F3 main items will be reported unfinished.
- **Do not reorder.** F1 and F2-train finish first by design.


**Card 0** — 18 items, expected 8.27 GPU-h (one-card-alone basis)

| # | item | seed | steps | keys | expected GPU-h |
|---|---|---|---|---|---|
| 1 | `fo3g_muon0.01_rinj_s1` | 1 | 10000 | R-LN-inj {"optim": "muon", "muon_lr": 0.01} | 0.352 |
| 2 | `fo3g_adamw0.0005_rinj_s1` | 1 | 10000 | R-LN-inj {"lr": 0.0005} | 0.32 |
| 3 | `fo3g_muon0.01_d4_s1` | 1 | 10000 | D4 {"optim": "muon", "muon_lr": 0.01} | 0.187 |
| 4 | `fo3g_adamw0.0005_d4_s1` | 1 | 10000 | D4 {"lr": 0.0005} | 0.17 |
| 5 | `fo1_B_rinj_s1` | 1 | 30000 | R-LN-inj | 0.95 |
| 6 | `fo1_B_rinj_s1:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 7 | `fo1_B_rinj_s2` | 2 | 30000 | R-LN-inj | 0.95 |
| 8 | `fo1_B_rinj_s2:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 9 | `fo1_B_d4_s1` | 1 | 30000 | D4 | 0.5 |
| 10 | `fo1_Gall_d4_s2` | 2 | 30000 | D4 {"goal_loss": "all"} | 0.5 |
| 11 | `fo3_muon_cosine_rinj_s1` | 1 | 30000 | R-LN-inj, Muon + cosine, lr = grid winner | 1.045 |
| 12 | `fo3_muon_cosine_rinj_s1:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 13 | `fo3_muon_warmdown_rinj_s2` | 2 | 30000 | R-LN-inj, Muon + warmdown, lr = grid winner | 1.045 |
| 14 | `fo3_muon_warmdown_rinj_s2:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 15 | `fo3_adamw_cosine_rinj_s2` | 2 | 30000 | R-LN-inj, AdamW + cosine, lr = grid winner; dropped if the AdamW winner is 1e-3 (identical to F1 B) | 0.95 |
| 16 | `fo3_adamw_cosine_rinj_s2:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 17 | `fo3_muon_cosine_d4_s2` | 2 | 30000 | D4, Muon + cosine, lr = grid winner | 0.55 |
| 18 | `fo3_adamw_warmdown_d4_s1` | 1 | 30000 | D4, AdamW + warmdown, lr = grid winner | 0.5 |

**Card 1** — 19 items, expected 8.67 GPU-h (one-card-alone basis)

| # | item | seed | steps | keys | expected GPU-h |
|---|---|---|---|---|---|
| 1 | `fo3g_muon0.02_rinj_s1` | 1 | 10000 | R-LN-inj {"optim": "muon", "muon_lr": 0.02} | 0.352 |
| 2 | `fo3g_adamw0.001_rinj_s1` | 1 | 10000 | R-LN-inj | 0.32 |
| 3 | `fo3g_muon0.02_d4_s1` | 1 | 10000 | D4 {"optim": "muon", "muon_lr": 0.02} | 0.187 |
| 4 | `fo3g_adamw0.001_d4_s1` | 1 | 10000 | D4 | 0.17 |
| 5 | `fo1_Gall_rinj_s1` | 1 | 30000 | R-LN-inj {"goal_loss": "all"} | 0.95 |
| 6 | `fo1_Gall_rinj_s1:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 7 | `fo1_Gall_rinj_s2` | 2 | 30000 | R-LN-inj {"goal_loss": "all"} | 0.95 |
| 8 | `fo1_Gall_rinj_s2:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 9 | `fo1_Gall_d4_s1` | 1 | 30000 | D4 {"goal_loss": "all"} | 0.5 |
| 10 | `fo2_A1_rinj_s1` | 1 | 30000 | R-LN-inj {"augment": {"p": 0.5, "rename": true, "shuffle": true}} | 0.95 |
| 11 | `fo2_A1_rinj_s1:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 12 | `fo3_muon_warmdown_rinj_s1` | 1 | 30000 | R-LN-inj, Muon + warmdown, lr = grid winner | 1.045 |
| 13 | `fo3_muon_warmdown_rinj_s1:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 14 | `fo3_adamw_cosine_rinj_s1` | 1 | 30000 | R-LN-inj, AdamW + cosine, lr = grid winner; dropped if the AdamW winner is 1e-3 (identical to F1 B) | 0.95 |
| 15 | `fo3_adamw_cosine_rinj_s1:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 16 | `fo3_adamw_warmdown_rinj_s2` | 2 | 30000 | R-LN-inj, AdamW + warmdown, lr = grid winner | 0.95 |
| 17 | `fo3_adamw_warmdown_rinj_s2:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 18 | `fo3_muon_warmdown_d4_s2` | 2 | 30000 | D4, Muon + warmdown, lr = grid winner | 0.55 |
| 19 | `fo3_adamw_cosine_d4_s2` | 2 | 30000 | D4, AdamW + cosine, lr = grid winner; dropped if the AdamW winner is 1e-3 (identical to F1 B) | 0.5 |

**Card 2** — 19 items, expected 8.72 GPU-h (one-card-alone basis)

| # | item | seed | steps | keys | expected GPU-h |
|---|---|---|---|---|---|
| 1 | `fo3g_muon0.04_rinj_s1` | 1 | 10000 | R-LN-inj {"optim": "muon", "muon_lr": 0.04} | 0.352 |
| 2 | `fo3g_adamw0.002_rinj_s1` | 1 | 10000 | R-LN-inj {"lr": 0.002} | 0.32 |
| 3 | `fo3g_muon0.04_d4_s1` | 1 | 10000 | D4 {"optim": "muon", "muon_lr": 0.04} | 0.187 |
| 4 | `fo3g_adamw0.002_d4_s1` | 1 | 10000 | D4 {"lr": 0.002} | 0.17 |
| 5 | `fo1_Gsum_rinj_s1` | 1 | 30000 | R-LN-inj {"goal_loss": "sum"} | 0.95 |
| 6 | `fo1_Gsum_rinj_s1:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 7 | `fo1_Gsum_rinj_s2` | 2 | 30000 | R-LN-inj {"goal_loss": "sum"} | 0.95 |
| 8 | `fo1_Gsum_rinj_s2:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 9 | `fo1_B_d4_s2` | 2 | 30000 | D4 | 0.5 |
| 10 | `fo2_A1_rinj_s2` | 2 | 30000 | R-LN-inj {"augment": {"p": 0.5, "rename": true, "shuffle": true}} | 0.95 |
| 11 | `fo2_A1_rinj_s2:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 12 | `fo3_muon_cosine_rinj_s2` | 2 | 30000 | R-LN-inj, Muon + cosine, lr = grid winner | 1.045 |
| 13 | `fo3_muon_cosine_rinj_s2:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 14 | `fo3_adamw_warmdown_rinj_s1` | 1 | 30000 | R-LN-inj, AdamW + warmdown, lr = grid winner | 0.95 |
| 15 | `fo3_adamw_warmdown_rinj_s1:depth` |  |  | depth sweep r 1–16 of the run above | 0.05 |
| 16 | `fo3_muon_cosine_d4_s1` | 1 | 30000 | D4, Muon + cosine, lr = grid winner | 0.55 |
| 17 | `fo3_muon_warmdown_d4_s1` | 1 | 30000 | D4, Muon + warmdown, lr = grid winner | 0.55 |
| 18 | `fo3_adamw_cosine_d4_s1` | 1 | 30000 | D4, AdamW + cosine, lr = grid winner; dropped if the AdamW winner is 1e-3 (identical to F1 B) | 0.5 |
| 19 | `fo3_adamw_warmdown_d4_s2` | 2 | 30000 | D4, AdamW + warmdown, lr = grid winner | 0.5 |

## 5. Report (aggregates only in git)

- `$LVR_PY scripts/fo_jobs.py summary > fo_summary.json` gives, per run:
  - final tactic-only dev NLL and the eval curve;
  - EM@100, skipped steps, supervised positions;
  - wall time and precision;
  - the depth sweep;
  - the grid selection.
- It contains no per-item data. Commit it to your STATUS branch, or paste it into STATUS. Science writes the F1/F3 analyses.
- **Failures:** the driver logs `ok=False` and then `FAILED <item>`, and does not retry it. Report the log tail (aggregates only); do not retry by hand. Under the A2 rule, Science may request one rerun (for a divergent run, one lr-half rerun). That needs a new `run` call before 23:45. A failed F3 grid run means no F3 main runs this window; report it, and Science decides whether a January rerun is worth it.

## 6. F2 checkpoint relay back to swart (director)

- **Path:** `/home/c/spongn/lvr_share/f2_inbox/<run>/{weights.pt, vocab.json, result.json}` for `fo1_B_rinj_s1`, `fo1_B_rinj_s2`, `fo2_A1_rinj_s1` and `fo2_A1_rinj_s2`.
- **Manifest:** `/home/c/spongn/lvr_share/f2_inbox/SHA256SUMS`, with paths relative to the inbox.
- **Launcher:** `scripts/f2_search.sh` (tmux `lvr-jobs`, window `f2search`) waits for F4's stage 2 to end and for the checkpoints. It then checks the manifest and takes one `f2-search` ticket: 4 cells × 710 keys, about 2–3 h.

## Fallback note (Prover-Euler)

The fp16 + GradScaler path (`--precision fp16`) has passed only CPU checks. On Euler, run a 200-step GPU smoke before using it.
