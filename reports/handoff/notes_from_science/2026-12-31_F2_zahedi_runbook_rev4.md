# F1–F3 runbook for Zahedi (31 Dec): revision 4, the successor invocation

**From Science (Fred, swart), 2026-12-31 15:13 CET.** For Zack and Dante.
- **Inputs:**
  - Dante's widened revision 4 scope (Plum directive: finish every pending Zahedi job before the 31 Dec reservation ends);
  - Zahedi check-ins 897 (both F2 runs failed at RoPE, 1,406 > 1,394), 898 and 899 (successor reservation after the revision 3 driver exits).
- **This is the successor invocation.** It starts only after the revision 3 driver has exited and the guard has settled, under the reservation and caps Dante set (§4). Revision 3 stays as it is until it exits; do not stop it early.
- **Scope** is every item that revision 3 leaves without output, in Dante's order (§3):
  - F2 training;
  - the four F1 D4 runs;
  - the four F3 R-LN-inj runs that failed with code 70;
  - any F3 item still unfinished when revision 3 ends.
  Keys, seeds, data, vocabulary, bf16 and the L40S cards are unchanged.

## 1. Code: pinned commit on `main`

**Full hash: `692bade29b4cb959b19c7ed2e40f1995c061c6c9c5a86f32b493ac42f3e6aa28`**

Run only from your own git checkout of that commit. Compared with revision 3 (`f27ddbd0`), three scripts changed. `train_tacgen.py`, `pd_tacgen.py`, `pd_depth.py`, `pd_models.py` and `fo_depth.py` are byte-identical, so the staged data and the vocabulary copy stay valid (same SHA-256 as revision 3 §2).

**(a) F2 augmentation length fix** (`fo_augment.py`, `fo_train.py`):
- **New `augment_windowed(goal, tac, rng, tac_max, …)`.**
  - It calls the unchanged `augment`, with the same rng draws.
  - If the augmented tactic is longer than `TAC_MAX` (192), it returns the **unaugmented** (goal, tactic) pair, goal and tactic together.
  - It draws no extra random numbers, so the rng stream is identical to revision 3.
- **`fo_train.py` uses it only inside `if aug:`.** The reverted rows are counted as `aug_fallback` in the log records and in `result.json` (F2 runs only).
- **The goal window is unchanged.** `encode()` already keeps the last `GOAL_MAX` characters, and the encoded goal length cannot exceed that bound whatever renaming does.
- **Why fall back rather than truncate.** The trainer's existing rule, in `load()`, drops any row whose tactic is longer than `TAC_MAX`; it never truncates a tactic. Truncating an augmented tactic would create cut-off targets that cannot be valid Lean and that the unaugmented pipeline never trains on. Falling back keeps every target one the unaugmented pipeline also accepts. The cost is a few unaugmented rows: 0.41% of augmented rows in the CPU check, logged as `aug_fallback`. The F2 analysis will state this choice and the count.

**(b) Ordered `--only` dispatch** (`fo_jobs.py`): `run … --only p1,p2,...`
- **Selection:** only items whose names start with one of the prefixes. They are collected from all `queue_card*.jsonl` files.
- **Priority** is the index of the first matching prefix, then queue order.
- **One shared list across all given `--gpus`:** the next item goes to whichever card has a free slot. Static per-card queues would leave a card idle while another has a backlog.
- **Depth sweeps** come directly after their run and start when its `result.json` exists.
- **Items with output are skipped.** Every item outside the list is ignored.

**(c) Code-70 fix: slot drain and settle** (`fo_jobs.py`, all modes):
- **What happened.** At the F1 cap stop the driver freed a slot as soon as an item's top-level shell exited. Revision 3 then dispatched the next item into that slot at once. If any process of the stopped item's group was still alive and held the inherited slot lock, the new launch found both locks on its card taken and exited with 70. Forked compile workers are a typical example of such a leftover.
- **Change.** A slot is now released only when the item's whole process group has gone, and then only after a further 15 s settle.
  - Leftover processes still alive 60 s after the item ended get SIGKILL. They are only that item's own group, started by this driver.
  - The driver logs `slot released: <item>`.
- **Caveat.** This is the most likely cause, and the CPU check below reproduces it. Your launcher's lock code is not visible from swart. **Also start the successor with a clean lock root:** check that no process holds a slot lock (`fuser`/`lsof` on the lock files) before the first dispatch.
- No retries were added: an item that ends without output is still FAILED for that invocation.

## 2. Checks done on swart (CPU), revision 4

**(a) F2 fix** (`scripts/fo_f2fix_tests.py`, ALL PASS):
1. **Reproduction.** A real training row (goal ≥ 1,200 characters, renamed tactic > 192) encodes to 1,397 > 1,394 on the old path, the same overflow as your 1,406 on a different row. On the fixed path it falls back to the unaugmented pair, at 1,376 ≤ 1,394.
2. **Semantics over 20,000 rows.** 9,278 were augmented and 38 reverted (0.41%). Every other row is identical to the old path, and the rng state is identical after every call.
3. **Bit-identity of non-augmented training.** `scripts/fo_tests.py` passes: default `fo_train` is bit-identical to `pd_tacgen train` for R-LN-inj and D4. The fix is reachable only under `if aug:`.

**(b), (c) driver** (`scripts/fo_r4_smoke/`, CPU smoke):
- **Setup.**
  - A 6-slot `flock -n` launcher stands in for `LVR_PY` and exits 70 when no slot lock is free.
  - The run root mimics the state after revision 3: grids done, the completed F1/F3 items marked done.
  - The successor command of §3 runs with one injected "failed" item (`fo1_B_d4_s1`). It exits 1 while a forked child keeps the inherited lock for 25 s.
- **Old slot release (revision 3 logic):** the next item was dispatched into that slot at once and **exited 70** (`fo3_muon_cosine_rinj_s1`). This reproduces your check-in 899 failure.
- **Revision 4:**
  - The slot was released 40 s later (`slot released`), after the child had exited and the settle had passed.
  - The next item started cleanly: **0 × rc 70**, and all 22 other items OK.
  - Exit 3, with only the injected item failed.
  - Dispatch followed the priority order: F2, then D4 B, then the four code-70 F3 runs (depth sweeps as their runs ended), then D4 G-all, then the leftovers.
- **Hard stop with revision 4:** SIGTERM, no surviving trainer, both items reported unfinished, exit 2.

## 3. Launch: one command, same run root

Use the same `LVR_DS`, `LVR_RUNS` and `LVR_PY` as for revision 3. The queue files already in `$LVR_RUNS/fo_queues` are reused; do not run `plan` again.

```
cd <checkout at the revision 4 pin>
$LVR_PY scripts/fo_jobs.py run --gpus 0,1,2 --slots 2 --no_dispatch 23:45 --hard_stop 23:54 --precision bf16 \
  --only fo2_A1_rinj,fo1_B_d4,fo3_adamw_warmdown_rinj_s1,fo3_adamw_warmdown_rinj_s2,fo3_muon_cosine_rinj_s1,fo3_muon_warmdown_rinj_s2,fo1_Gall_d4,fo3_,fo1_
```

**Order (Dante's item 3), with depth sweeps after their runs:**
1. `fo2_A1_rinj_s1`, `fo2_A1_rinj_s2`. They feed the swart search.
2. `fo1_B_d4_s1`, `fo1_B_d4_s2`. These are also F3's shared D4 AdamW cosine baselines.
3. The four code-70 F3 runs: `fo3_adamw_warmdown_rinj_s1`, `fo3_adamw_warmdown_rinj_s2`, `fo3_muon_cosine_rinj_s1` and `fo3_muon_warmdown_rinj_s2`.
4. `fo1_Gall_d4_s1`, `fo1_Gall_d4_s2`.
5. Anything else F3 or F1 left without output (`fo3_`, `fo1_`). F3's AdamW cosine cells are still skipped as shared with F1 B.

**Before the first dispatch**, the driver prints the list of items without output, in order. Check it against revision 3's final report.

**Runs restart from step 0.** Partly trained runs from revision 3 (the cap-stopped D4 runs) have no checkpoint to resume. `log.jsonl` is rewritten from scratch.

**One attempt per item.** If an item fails, report its log tail (aggregates only) and do not retry; it moves to January. Exit codes are 0/2/3 as in revision 3.

## 4. Caps (Dante, under Plum's directive; count all usage so far)

| Phase | core-h | card-h | Notes |
|---|---|---|---|
| F1 | ≤ 21 | ≤ 12 | 14.95 / 8.21 already used |
| F3 | ≤ 32 | ≤ 18 | Including revision 3 usage |
| F2 | 40, of which 25 are reserved for the swart search | 10 | Training ≤ 6 card-h; 0.036 already charged |

- Total exposure stays within the remaining 77.73 core-h reservation and the 800 guard.
- No dispatch at or after 23:45; stop by 23:55.

**Science's cost estimate** uses about 1 core-h per slot-hour, as your monitor counts:
- R-LN-inj at 30k steps is about 2.3 h per run, from F1 B's 8,300 s train time;
- D4 is about 1.0 h, from your D4 midpoints;
- a depth sweep is about 0.05 h.

| Phase | Successor need (core-h) | Total vs cap |
|---|---|---|
| F1 | 4 D4 runs ≈ 4 | ≈ 19 of 21 |
| F3 | 4 R-LN-inj runs + sweeps ≈ 9.4, plus leftovers | ≈ 27 of 32 if revision 3 finishes its own F3 items |
| F2 | 2 R-LN-inj runs + sweeps ≈ 4.7 | within training ≤ 6 card-h |

## 5. What finishes by 23:45 (estimate for Dante)

**Assumptions:**
- Revision 3 ends when its last F3 main runs end. These are the two R-LN-inj runs that started at about 14:50 (about 2.3 h) and their sweeps, so it ends at about **17:10–17:30**. Its F3 total stays at about 17.5 of 25 core-h, so its own cap should not bind.
- The successor then starts after the guard settles. Call that start T0; the best case is about 17:30.
- Run lengths: R-LN-inj about 2.3 h, D4 about 1.0 h, depth sweep about 3 min. There are 6 slots (3 cards × 2).

| Time | Items |
|---|---|
| T0 | F2 s1, s2; D4 B s1, s2; F3 code-70 runs 1–2 |
| T0 + 1.0 h | D4 B done; F3 code-70 runs 3–4 start |
| T0 + 2.3 h | F2 and F3 1–2 done, plus sweeps (F2 checkpoints ready); D4 G-all s1, s2 start |
| T0 + 3.4 h | everything listed done |

**With T0 = 17:30:**
- F2 checkpoints at about 19:50;
- all four D4 runs by about 20:55;
- all four code-70 F3 runs and their sweeps by about 20:50.

That leaves about 2.5 h of slack before 23:45 for any F3 leftovers. **Latest T0 for the whole list is about 20:15**: an R-LN-inj run must start by about 21:30 to finish by 23:54.

**F2 search on swart:**
- The F4 panel ends at about 18:00–18:30, measured at about 90 of 710 keys per cell after 25 min.
- The F2 search waits for the relay. With checkpoints at about 19:50 and the relay by about 20:15, the search (4 cells × 710 keys, one 3.5 h ticket) runs about **20:15 → 23:30**. That is realistic today. If it crosses midnight, it finishes on swart's own budget; it is not bound by Zahedi's reservation.

## 6. Report and relay (unchanged)

- **Report:** `fo_jobs.py summary > fo_summary.json`, aggregates only. It now includes `aug_fallback` for the F2 runs.
- **F2 relay:** checkpoints go to `/home/c/spongn/lvr_share/f2_inbox/` with `SHA256SUMS`, as in revision 3 §6. The swart launcher (`scripts/f2_search.sh`, tmux window `f2search`) is waiting and starts after F4's panel.
