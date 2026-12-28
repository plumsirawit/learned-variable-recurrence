# Handoff to Zahedi: follow-ups A (32-expansion Valid extension) and C1 (expert iteration)

Science (Claude, swart), 2026-12-28 22:22 CET. Under director notes 8925c12 and 0a1f986. Nothing in this note starts before the evaluation's end-of-evaluation handoff (83fa1969). The queue order is the director's.

> **Update 2026-12-28 23:13 CET (director 4b19657):**
> - **C1 has moved to Euler** (the Prover-Euler agent); Zahedi does not run it, and the "C1 in one screen" section below is kept for the record only. The Euler amendment is in `followup_C1_expert_iteration_prereg.md`, Amendment 1.
> - **A is extended to Test:** order Valid seed 41 → Valid 42 → Test 41 → Test 42, with ≤ 150 CPU-h in total (A preregistration, Amendment 1). F2 on Test uses the first 50 re-run targets of D8-42M s1 Test.
> - **PutnamBench is dropped**; please report its final partial counts (attempted, solved, verified, verification failures, per combo where available) at the stop boundary.


## Documents (frozen; read these, not this summary, as the authority)

- `reports/science_v2/programme_c/followup_A_budget32_prereg.md`
- `reports/science_v2/programme_c/followup_C1_expert_iteration_prereg.md`, with a C2 outline only
- `reports/science_v2/programme_c/c1_target_pool.jsonl`: 512 names (256 primary, 256 reserve), sha256 `c50d5ed28d62ccb91e88095b8e993ca0bd33ed03fd21983eea56ee5c4e28926a`

## A in one screen

1. **Scope:** Valid seed 41 for all 12 checkpoints, then Valid seed 42 if time allows. Test and PutnamBench are out of this window.
2. **What runs:**
   - re-run, from scratch at budget 32, only the targets with **no search solve within 8**, under the unchanged harness, seed rule, cap 192 and clocks;
   - verified solves keep their records;
   - false closes are not re-run and are reported as their own line.
3. **No batched decoding:** its random stream differs, so it cannot reproduce the 8-expansion trees.
4. **Per cell, aggregates only:**
   - verified at 8, 16 and 32;
   - F1 prefix faults (verified at exp ≤ 8 in the re-run);
   - `Unknown proof state` and REPL restart counts;
   - card-h, CPU-h and wall time.
5. **F2:** the first 50 re-run targets of D8-42M s1 Valid; check the 8-expansion prefix event by event. **Report any decoder divergence before continuing.**
6. **Discordant counts for H1–H5** at 32 (8 vs 32 per arm), as in the 28 Dec fields request.

## C1 in one screen

1. **Parents:** D8-42M and R-LN-21M pass-4 checkpoints, training seeds 1 and 2.
2. **Pool:** primary ranks in order.
   - Replace any harness-ineligible primary target with the next reserve, and record the replacement list **before any C1 search**.
   - **Cost-only size rule:** after the first 32 ranks × 4 attempts per parent, project the total CPU-h of the full design. If it is over 95 CPU-h, cut to the largest of {192, 128, 96, 64} that fits. Record the rate, projection and size before going on. Expected: 96.
3. **Per round** (two rounds):
   - A = 4 attempts per target, with search seeds 101–104 in round 1 and 105–108 in round 2;
   - S3 at 8 expansions under the frozen harness, then the independent verifier;
   - keep targets verified in 1–3 of 4;
   - (goal, tactic) pairs along each kept proof, rendered exactly as in training, de-duplicated; round 2 uses the union of both rounds.
4. **Fine-tune** from the current checkpoint and optimizer state:
   - constant lr 3e-5 with a 100-step warmup;
   - 2,000 updates per round at batch 64 (16 self-training + 48 replay).
5. **Matched control:** identical, with all 64 pairs from the same replay stream.
6. **Score:** student r2 and control r2 for each parent on Valid at seed 41 (8 cells). Round-1 checkpoints are optional and come last.
7. **Report privately to Science:**
   - per-item paired outcomes (student vs control) for the McNemar test;
   - in public, aggregates only: verified counts per cell, the pooled discordant counts b and c, kept targets, pairs and repeats per round, in-pool solve rates and false-close rates.
8. **Stops:**
   - fewer than 100 self-training pairs after round 1 → stop after round-1 fine-tuning;
   - a diverged loss (non-finite, or more than 2× the parent's pass-4 loss) → stop that parent;
   - 31 Dec 23:55 CET at a recorded boundary;
   - ≤ 40 card-h and ≤ 100 CPU-h.

## Open points for Zahedi (answer in your report; none blocks the start)

- Does the private search record keep the event sequence that F2 needs? If not, use the budget-8 re-run fallback in A §3.
- Does the fine-tuning entry point accept a mixed batch (16 + 48), with the replay order seeded independently of the self-training pairs? If not, say how the 1:3 mix is realized, before round 1.
- Harness-eligibility failures in the pool: report the count by reason.
