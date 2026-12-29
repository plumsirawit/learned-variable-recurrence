# Follow-up A: 32-expansion extension of the pretrained evaluation (preregistration, frozen 2026-12-28 22:19 CET)

**Authority:** director notes 8925c12 §A and 0a1f986 (queue revision), on Plum's approval.
- Zahedi runs it after both evaluation waves are reconciled and the end-of-evaluation handoff exists (note 83fa1969).
- Science fixes the analysis below before any 16- or 32-expansion outcome exists.
- The results are **descriptive and potentially exposed**: the v0.3.2 checkpoints trained on all published pairs.

## 1. Scope and order

1. **miniF2F Valid, search seed 41.** All 12 checkpoints. Report.
2. **miniF2F Valid, search seed 42**, if time remains before 31 Dec 23:55 CET (0a1f986 item 3).
3. Test, then PutnamBench, only on a later decision. Not part of this authorization window.

## 2. What is re-run (exact prefix property, evaluation.md §2)

For each (checkpoint, panel, search seed) cell, the targets fall into three classes:

| class at budget 8 | action at budget 32 |
|---|---|
| **verified solve** | not re-run; keeps its result and its `exp` |
| **search solve that failed cold verification** | not re-run. By the prefix property the 32-expansion search stops at the same false close (the harness stays fixed, 83fa1969), so it stays unverified. It is counted as unverified at 16 and 32 and reported as its own line. |
| **no search solve within 8 expansions** | re-run **from scratch** at budget 32 with the unchanged harness, checkpoint, search seed (same deterministic per-theorem seed rule), decoder, generation cap 192, 10 s tactic limit and 1,800 s theorem clock |

- Each proof found at budget 32 is credited at its own expansion `exp`. That gives cumulative verified at 8, 16 and 32 from one run.
- **Batched decoding is not used.** Its per-request sampler draws a different random stream (batched_decode_validation.md, Stage 1), so it cannot reproduce the recorded 8-expansion trees. Under 8925c12 §A it is therefore ineligible.

## 3. Prefix-fidelity checks (reported separately; they never change a count)

- **F1, all re-runs.** A re-run target that finds a verified proof at `exp` ≤ 8 is a **prefix fault**: the recorded 8-expansion search had no solve.
  - Count it as verified at its expansion in the 32-run's own anytime counts.
  - Do **not** add it to the frozen budget-8 cell, which stays as recorded.
  - Report the fault count and rate per cell.
- **F2, fixed sample of 50 re-runs.** The sample is the first 50 re-run targets of the D8-42M s1 Valid cell in common target order.
  - Check that the first 8 expansions reproduce the recorded search: the same root candidates, the same sequence of Lean calls and responses, and the same frontier at expansion 8.
  - If the original private record lacks the event sequence, re-run these 50 at budget 8 alongside and compare the budget-8 and budget-32 event prefixes.
  - Divergences are classified as Lean or REPL (timeout, `Unknown proof state`, restart) or as decoder. Any decoder divergence is reported to Science and the director before the next cell continues.
- **Counted per cell:** `Unknown proof state` events and REPL restarts, which give the harness-fault rate.

## 4. Endpoints and analysis (aggregates only)

**Per cell:**
- verified at 8 (as recorded), 16 and 32;
- new verified solves at 9–16 and 17–32;
- searches re-run;
- timeouts, clock expiries, infrastructure errors and verification failures among re-runs;
- Lean calls, CPU-h, card-h and wall;
- F1 and F2 results.

**Primary (descriptive):**
- Per architecture, the Valid verified rate at 32 expansions, as the mean over the 2 training seeds at search seed 41.
- Also the gain from 8 to 32 in points, with a binomial SE.

**Secondary:**
1. **Does the architecture ordering at 8 change at 32?** Report the rank orders and the five preregistered contrasts H1–H5 at 8, 16 and 32.
   - Differences within about 1 SE are reported as "no separation".
2. **C3, budget-matched restarts.** Compare the single 16-expansion run (seed 41) against the union of the two independent 8-expansion runs (seeds 41 and 42). The expansion budget is matched, 16 vs 8 + 8.
   - This is the only place a seed union appears. It is explicitly a **restart portfolio**, never a single-run score.
   - Report Lean calls for both sides. If Lean calls differ by more than 20%, flag the comparison as not call-matched.
   - The 32-vs-restarts comparison needs 4 seeds. It is not available and not extrapolated.
3. **Paired gains:** per contrast, the aggregate discordant counts at 32 (A solves and B does not, and the reverse), so a paired McNemar test is possible. The counts are computed privately by Zahedi, aggregates only (as in the Science request of 28 Dec).

**Never:** pool Valid with Test, report a union as a single-run rate, or select checkpoints by outcome.

## 5. Budget and stopping

- **Caps:** ≤ 40 card-h and ≤ 75 CPU-h for Valid seed 41 (0a1f986: about 10 h estimated). Seed 42 needs its own projection reported before it starts, within the 8925c12 §A cap of ≤ 40 card-h and ≤ 150 CPU-h in total.
- **Hard stop:** 31 Dec 23:55 CET, at a recorded boundary (completed cells only; a partial cell is reported as partial with attempted counts).
- **Stop and report** if F2 shows any decoder divergence, or if the prefix-fault rate F1 exceeds 2% of re-runs in any cell.

## Amendment 1 (2026-12-28 23:12 CET): Test extension and the revised order (director 4b19657)

Frozen before any 16- or 32-expansion outcome exists for any panel, and before any Test re-run.

- **Order** (replaces §1):
  1. Valid, seed 41;
  2. Valid, seed 42;
  3. **Test, seed 41**;
  4. **Test, seed 42**.

  Each step runs only after the previous one is reported. Steps 3 and 4 are added by 4b19657.
- **Test rules:** identical to Valid in §§2–4.
  - Re-run only the targets with no search solve within 8; verified solves and false closes keep their recorded results.
  - No batched decoding.
  - F1 on every re-run.
  - **F2 on Test:** the first 50 re-run targets of the D8-42M s1 Test cell, in common target order. It is checked event by event as for Valid, and any decoder divergence stops the step.
  - Endpoints, contrasts H1–H5, C3 (Test 16-expansion run seed 41 vs the union of the Test 8-expansion runs at seeds 41 and 42) and discordant counts as in §4, reported per panel.
  - **Valid and Test are never pooled.**
- **PutnamBench:** dropped by owner decision (4b19657). It is not part of A.
- **Budget** (replaces §5's caps):
  - **≤ 150 CPU-h in total across the four steps**, with card-hours within the same window (8925c12 §A: ≤ 40 card-h);
  - stop wherever the budget or the 31 Dec 23:55 CET window runs out, at a recorded boundary;
  - before each step, Zahedi reports the projected CPU-h from the previous step's measured rate. If a step's projection exceeds the remaining budget, it runs checkpoint by checkpoint in roster order until the budget is reached. Completed cells are reported, and the rest are reported as not run.
- Everything else in this preregistration is unchanged.

## Amendment 2 (2026-12-29 19:12 CET): resource amendment, caps only (owner decision, director `2026-12-29_zahedi_budget_raise.md`)

This changes resources only. Science records it after step 1 had started. Nothing here depends on any follow-up A outcome.

**New caps:**

| Limit | Old (Amendment 1 / 8925c12 §A) | New |
|---|---:|---:|
| Follow-up A CPU-hours, all four steps | 150 | **400** |
| Follow-up A card-hours, all four steps | 40 | **200** |
| zahedi CPU guard total (`track_d2/cpu_budget.py` LIMIT) | 550 | **700** |

The guard total covers:
- Programme C (about 270 h, closed);
- follow-up A (≤ 400 h);
- the single-tactic pilot, under its own unchanged cap of 20 core-h.

**Unchanged:**
- **Order:** step 1 Valid seed 41, step 2 Valid seed 42, step 3 Test seed 41, step 4 Test seed 42. Each step runs only after the previous one is reported.
- **What is re-run,** F1 on every re-run, the F2 checks (Valid and Test), the endpoints, H1–H5, C3, the discordant counts, and never pooling Valid with Test.
- **Harness and decoder:** the frozen decoder, and no batched decoding.

**Projection rule (as in Amendment 1, with the new caps).**
- Before each step launches, Zahedi pushes to Git a fresh projection of that step's CPU-h and card-h, from the previous step's measured rate.
- If a step's projection exceeds the remaining budget, it runs checkpoint by checkpoint in roster order until the budget runs out.

**Stop:** 31 December 23:55 CET at a recorded boundary, with no new dispatch from 23:45.

**Reporting.**
- Completed cells are reported.
- A partial cell or step is reported as partial, with its attempted counts.
- Anything not started is reported as not run.
- A contrast is computed only over cells completed for both of its arms in the same panel and seed.

**Cards.** Workers may use cards that yield through the voluntary handoff, sized to the free cards and cores, within the 128-CPU host ceiling and the per-worker taskset rules. If a card is taken back, the step continues on the remaining cards. Card placement never changes a count. The F1 and F2 checks guard decoder fidelity on every card.

