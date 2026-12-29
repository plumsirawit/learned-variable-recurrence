# Follow-up C1b: second expert-iteration attempt (preregistration, FROZEN 2026-12-29 15:53 CET)

**Status:** frozen 2026-12-29 15:53 CET by Science (swart), after D2 and D3 reported (Euler check-in 26, `297a77df`) and before any C1b search or training. Drafted at `a104008b`. The only changes since the draft are the filled-in §0 and the exact budget in §5. Diagnosis report: `followup_C1_diagnosis_report.md`.

**Authority:**
- director `592309be` (owner approval: "yes you can go ahead with the attempt");
- the director's C1b input after D0–D3;
- the director's acceptance of the C1b-val / C1b-report split.

**Executor:** Prover-Euler on Euler, with the existing C1 code, parents and environments (C1 prereg Amendments 1–2). Science analyses and reports.

## 0. D0–D3 readings this design responds to (filled in at freeze)

- **D0:** no re-heat, since pass 4 ended at the 3e-5 floor. The control's replay loss falls below the parent's late pass-4 level in 4 of 4 parents (memorization reading).
- **D1:** control r2 against parent 29 / 51, two-sided p = 0.018.
- **D2: memorization signature.** On the post-pin slice, control r2 − parent is +0.074 nats/token [90% +0.069, +0.079], 4 of 4 parents. On the train reference it is −0.0051, so unseen loss rises while in-sample loss falls.
  - The rise grows from round 1 to round 2 in both arms.
  - The student is less damaged than the control (−0.009).
  - D8 parents are hurt about 3.5× more than R-LN parents.
- **D3: "sharper" not met** (2 of 4 parents, both D8), and no parse drop. The decoder therefore stays unchanged.

**Consequences, fixed now:**
- No C1b student continues training on the 1.16M replay stream. Each round restarts from the pretrained parent.
- Update counts are small (≤ 4 epochs over the self pairs), and both lr values are below C1's 3e-5.
- The stopping point and lr are chosen on held-out post-pin NLL (C1b-val), so a student cannot drift far from the parent's unseen-data loss without that being visible.
- The decoder is unchanged (D3).

## 1. Question

With the base update fixed, does expert iteration on the model's own verified proofs raise verified solves on miniF2F Valid beyond a matched control? The update is fixed by restarting from the parent, a low decaying lr, capped self-pair epochs, and early stopping on unseen-data loss. The endpoint and test are unchanged from C1.

## 2. Parents, pool and data slices

**Parents:** the same 4 pass-4 checkpoints (D8-42M s1/s2, R-LN-21M s1/s2), hashes as in C1.

**Pool:** the full C1 pool file `c1_target_pool.jsonl`, sha256 `c50d5ed2…926a`.
- All 512 ranks (primary 0–255 and reserves 256–511), minus the ineligible targets.
- Eligibility follows C1 Amendment 2.
- The eligible set and the count for each ineligibility reason are recorded before any search.
- Same exclusions as C1: miniF2F, PutnamBench, the development panel, and the dev and test splits.

**Post-pin unseen-data slices,** from the D2 slice: Mathlib `e06742a`, 644 declarations, 160 files, 9,047 pairs.
- Sort the 160 file paths bytewise.
- Shuffle them with Python `random.Random(20261230).shuffle`.
- The first 80 files form **C1b-val**, the remaining 80 **C1b-report**.
- C1b-val is used only for C1b's stopping and lr choice. C1b-report is used only to report.
- Record the pair and declaration counts of each half before any training.
- D2 itself still reports on the whole slice, as frozen.

## 3. Procedure (per parent; rounds r = 1, 2)

1. **Search** with the round's search model: the parent in round 1, the round-1 student in round 2.
   - The pool runs under the frozen C1 harness and decoder: S3, k = 8, T = 1, generation cap 192, 10 s / 1,800 s.
   - Use the expansion budget B and the A attempts per target set by the cost rule in §5.
   - Search seeds are 101 to 100 + A in round 1 and 201 to 200 + A in round 2, never 41 or 42.
2. **Verify** with the unchanged independent cold full-file verifier.
3. **Adaptive filter:** keep a target if it is verified in at least 1 and at most ⌊0.75 · A⌋ of its A attempts (1–3 of 4, or 1–6 of 8). This is the C1 rule, 1–3 of 4, scaled to A.
4. **Self pairs:**
   - For every verified proof of a kept target, take the (goal state, tactic) pairs of **every closed subgoal in that search tree**. A subgoal counts as closed when the REPL reports it closed within the tree of a search whose root proof verified. This includes alternative closing branches, not only the final path.
   - Render the pairs exactly as in training.
   - Deduplicate identical pairs across attempts and branches.
   - Round 2's set is the union of the round-1 and round-2 sets.
   - Closed subgoals in unsolved searches are **not** used, since they are not independently verified.
5. **Fine-tune, restarting from the pretrained parent** (weights and pass-4 AdamW state), not from the previous round's student.
   - **Batch:** 64 rows, of which 48 are self pairs and 16 are replay rows drawn in a fresh seeded order (seed 20261231 + r) from the v0.3.2 occurrences.
   - **Updates:** U_max = ⌈4 · N_self / 48⌉, i.e. at most 4 epochs over the round's self pairs. There is a floor of 50 updates.
   - **Schedule:** a 20-update linear warmup to lr_peak, then cosine decay to 0 at U_max.
   - **lr grid (fixed now):** lr_peak ∈ {3e-6, 1e-5}. Both are below C1's 3e-5, which D0 and D1 implicate.
   - **Early stopping and lr choice:** score C1b-val NLL every ⌈U_max / 8⌉ updates. The round's student is the (lr_peak, checkpoint) with the lowest C1b-val NLL. Update 0, the parent itself, is not a candidate. Ties within 1e-4 nats go to the lower lr, then the earlier checkpoint.
6. **Matched control:**
   - the same parent restart and optimizer state;
   - the same lr_peak, schedule and U_max;
   - taken at the **same update count** as the selected student checkpoint;
   - every batch is 64 replay rows from the same replay stream;
   - no selection of its own.

## 4. Scoring and endpoints

**Primary scoring:** student r2 and control r2 for each of the 4 parents, so 8 cells. Each is scored on miniF2F Valid (244) at search seed 41 under the frozen protocol, at budget 8, on Euler.

**Reference:** the Euler parent re-scores from C1 (no new scoring) are reported as a third row.

**Primary endpoint and test, unchanged from C1:**
- Δ = verified(student r2) − verified(control r2), paired by (arm, seed) and by item.
- An exact one-sided McNemar test on the pooled discordants.
- **"C1b beats its control" iff all hold:**
  - pooled Δ > 0;
  - p < 0.05;
  - Δ > 0 in ≥ 3 of 4 pairs.

**Secondary (descriptive):**
1. **C1b-report NLL** for the parent, students and controls (both rounds).
2. **D3** (D3-train and D3-post; entropy rate, first-token entropy, distinct share and parse share) for students and controls.
3. Student and control against the parent on Valid (b, c).
4. Round-1 cells, scored only if the budget allows, after the primary cells.
5. Pool statistics:
   - in-pool solve rates;
   - kept targets;
   - N_self per round and the share coming from non-final branches;
   - the share of stated-proposition steps;
   - verification failures.
6. The selected lr_peak and update count per parent and round.

**Gate:** C2 stays closed unless C1b beats its control.

## 5. Budget and cost-only rule

**Budget:** the C1 remainder: 80 GPU-h and 600 consumed core-h, minus C1 (28.3 GPU-h, 203 core-h), minus D0–D3 (about 1.5 GPU-h; about 6.5 core-h for tracing, dumps and environment builds). That leaves **50.2 GPU-h and 390.5 consumed core-h**.
- The open-weight pilot runs under its own approval and is not counted here.
- Stop at the next boundary if consumed CPU passes 95% of the remainder or GPU passes 95%.
- Anything beyond goes back to Plum.

**Scoring reserve:** 8 primary cells, i.e. 1,952 searches at the C1 per-search rate, plus fine-tuning and NLL scoring.

**Settings ladder (fixed now; the rule looks only at cost).** Round 1 starts in rank order, interleaved over parents, at rung L1. After the first 32 ranks × A attempts per parent, Prover-Euler projects the full design's GPU-h and consumed core-h from the measured rates, scoring reserve included. Budget-8 rates come from C1's measured rates. The run then takes the **first** rung whose projection fits 95% of both remainders:

| rung | budget B | attempts A | pool |
|---|---|---|---|
| L1 | 16 | 6 | all eligible of 512 |
| L2 | 16 | 4 | all eligible |
| L3 | 8 | 6 | all eligible |
| L4 | 8 | 4 | all eligible |
| L5 | 8 | 4 | ranks 0–383 eligible |
| L6 | 8 | 4 | ranks 0–255 eligible |

- If even L6 does not fit, stop and report to the director.
- Searches already done at L1 settings count if the chosen rung keeps B = 16. Otherwise round 1 restarts at the chosen rung, and the L1 measurement searches are reported but not used.
- The measured rates, the projections and the chosen rung are recorded before any further pool search.

**Stop rules:**
- **Insufficient signal:** fewer than 100 self pairs over all 4 parents in round 1. Report and stop after round 1.
- **Divergence:** non-finite loss, or C1b-val NLL more than 0.1 nats above the parent's at every checkpoint of both lrs. In that case report "no update improves unseen-data loss", train no further for that parent, and still score its best checkpoint as the student. Its control is taken at the same update count.

## 6. Order and reporting

**Order:**
1. Freeze.
2. Split C1b-val and C1b-report; record the counts.
3. Eligibility, then round 1 searches.
4. Cost rule.
5. Round 1 fine-tunes, including lr and stopping.
6. Round 2 searches and fine-tunes.
7. Primary scoring.
8. Secondary scoring.

**Reporting:**
- Aggregates go in Prover-Euler's STATUS. Per-item and per-pair data stay on Euler.
- Science writes the report in `reports/science_v2/programme_c/`.

## 7. Later variant (stated, not frozen)

A C1b variant on **out-of-sample statements**: Formalpedia's statement-only pool, in place of the in-sample training-split pool. It needs Plum's separate pool approval after v0.5 clears, and its own preregistration.

## 8. Amendments

### Amendment 1 (conditional decoder) — 29 December 2026, written before any C1b round-1 data

**Source.** Director note `2026-12-29_kv_cache_decoder.md`, on Plum's request. Science recorded it while every L4 round-1 job was still queued (Prover-Euler check-in 30). The L1 measurement searches and the fine-tune code tests are not round-1 data: §5 already reports the L1 searches as unused.

**Decoders.**
- **F** is the frozen, uncached fp32 `EvalPolicy.sample`.
- **K** is the KV-cached fp32 decoder that Prover-Euler builds under that note. K keeps everything else identical: sampling call and seed stream, k, T, row-0 greedy, the 192-token cap and EOS handling. The old path stays selectable by flag.
- Lower precision (bf16/fp16) is not adopted in either case.

**Condition P.** K passes check (c) of the director note exactly:
- D8-42M s1 on `hwcmp50` (miniF2F Valid, seed 41) matches Zahedi's 50 outcomes on every item, in solved, expansion and verified;
- R-LN-21M s1 on the same 50 targets matches the C1 Euler parent re-score on every item.

The result goes in `reports/prover_euler/STATUS.md` with K's code hash. The time that counts is the commit time on `prover-euler`, and it must be **before T0**. T0 is the Slurm start time of the first C1b round-1 L4 search job (seeds 101–104).

**Rule. The decision is taken once, at T0, and recorded in STATUS.**
- **If P holds before T0, C1b uses K for every search:**
  - round-1 and round-2 pool search;
  - the 8 primary cells;
  - round-1 cells, if they are scored;
  - the reference row. The 4 parents are re-scored on miniF2F Valid at seed 41 and budget 8 with K, 976 searches. This replaces "no new scoring" in §4. The C1 Euler re-scores under F are then shown beside it, descriptively, as a decoder check.
  - Queued jobs are switched to K before they start.
- **Otherwise C1b uses F throughout,** as frozen, and K is never used in C1b. The queued jobs are not held for K.

**Never mixed.**
- Every C1b search record logs the decoder (F or K) and its code hash.
- Science's report asserts that a single decoder covers all C1b search records.
- A record made with the other decoder is discarded and re-run with the chosen one, on C1b's ledger.
- Comparisons with C1 (which ran on F) are descriptive, unless C1b also ran on F.

**Unchanged.**
- **Cost rung:** L4 stays, whatever K's speed. The §5 projection is not recomputed. The 95% stop rule applies to measured spend.
- **K's parent re-score** is charged to C1b's ledger. That is about 1.3 GPU-h at F's Valid rate, which brings L4's projected 44.2 GPU-h to about 45.5, inside the 47.7 limit. K's build and validation (≤ 4 GPU-h) are charged to the January Programme C allowance, not to C1b.
- **NLL** (teacher-forced) and **D3** keep their frozen procedures. D3's own sampler is a measurement tool from the diagnosis spec. It is not the search decoder, and it does not change here.
- **Endpoints, tests and the C2 gate** are unchanged.

### Amendment 1b (decoder tolerance rule) — 29 December 2026 18:50 CET, written before any validation result and any round-1 data

**Source.** Owner decision, recorded in director note `2026-12-29_c1b_decoder_tolerance.md`. It replaces Amendment 1's **condition P** (exact parity before T0) and its **timing rule**. Everything else in Amendment 1 stands: the decoder definitions F and K, never mixed, decoder logging, rung L4, ledgers, NLL and D3 unchanged, and no lower precision.

**Hold.** C1b's round-1 pool jobs and fine-tune test jobs are held until the decoder decision. Validation job `bc1824e9` (steps (a)–(d)) runs on the January allowance (≤ 4 GPU-h).

**Rule, fixed now. ADOPT K for all of C1b if all three hold:**
1. **Item match ≥ 97 of 100.** Validation (c) covers 100 `hwcmp50` searches:
   - D8-42M s1, 50 items against Zahedi's outcomes;
   - R-LN-21M s1, the same 50 targets against the C1 Euler parent re-score.

   An item matches when solved, expansion and verified are all equal.
2. **Verified count within 1 per model.** For each model, |verified(K) − verified(reference)| ≤ 1 over its 50 items.
3. **Speed-up ≥ 1.5× per search.** From validation (d): (total wall time under F) / (total wall time under K) over the same timed searches, on the same device class and under comparable load, must be ≥ 1.5. If (d) times one search per decoder, that one ratio is used.

**How Science reads "an exact match adopts".** A 100/100 match satisfies conditions 1 and 2. Condition 3 still has to hold. If the director means that an exact match adopts K whatever its speed, a correcting note before the validation result replaces this sentence.

**Otherwise C1b keeps F.**

**Decision and release.**
- Prover-Euler records the decision in its STATUS with:
  - the matched-item count per model;
  - the verified counts;
  - the speed-up and how it was measured;
  - K's code hash.
- Validation (a) (maximum logit difference per architecture) and (b) (share of differing samples) are reported descriptively. They do not enter the rule.
- **C1b is released as soon as the decision is recorded,** under the decoder the rule picks.
- **If no decision is recorded by 30 December 12:00 CET,** C1b is released under F, and K is not used in C1b.

**If K is adopted, it covers every C1b search:**
- round-1 and round-2 pool search;
- the evaluation searches of fine-tuned students and controls, including the 8 primary cells and any round-1 cells;
- a re-score of the parent reference row: the 4 parents on miniF2F Valid at seed 41 and budget 8, 976 searches, charged to C1b's ledger.

**Comparisons across decoders.**
- Under K, Δ (student − control) and the C2 gate are computed only from K records.
- A comparison with C1 (decoder F) is labelled cross-decoder and kept descriptive. That includes the parents' F re-scores, shown beside their K re-scores as a decoder check.
- **Teacher-forced NLL** (selection on C1b-val, report on C1b-report) and **D3** use no search decoder, so they are unchanged.

The cost rung stays L4. The single-tactic pilot keeps F.

### Amendment 1c (cached decoder now) — 29 December 2026 19:38 CET, written before any C1b round-1 data

**Source.** Owner decision, recorded in director note `2026-12-29_c1b_cached_decoder_now.md`. **It replaces Amendment 1b's hold and tolerance rule**, and with it Amendment 1's condition P. Amendment 1's definitions of F and K, the logging of the decoder and its hash, and "never mixed" all still apply.

**Decoder: K, the KV-cached fp32 decoder at `bc1824e9`, `--decoder cached`, from the start.** It covers every C1b search:
- round-1 and round-2 pool search;
- the evaluation of fine-tuned students and controls: the 8 primary cells, and round-1 cells if scored;
- a **re-score of the parent reference row** (4 parents, miniF2F Valid, seed 41, budget 8, 976 searches, on C1b's ledger).

Fine-tune selection on C1b-val, the C1b-report NLL and D3 are teacher-forced or use their own frozen procedures, so no search decoder is involved in them. The rung stays L4. Lower precision is not adopted.

**Guard (the only gate).** Before any C1b job starts, the running CPU smoke must show for R-LN-21M what it showed for D8-42M:
- maximum |Δ logit| ≤ 1e-3 against F;
- identical sampled candidates.

If the guard fails **before any C1b job starts**, the jobs are cancelled and resubmitted with F, and C1b runs on F throughout.
If the jobs start first, they continue on K. The smoke result, pass or fail, then goes into the report's limitations.

**Validation, descriptive only.** It runs in parallel on zahedi and never gates C1b:
- (c) the 50 `hwcmp50` targets with K, for D8-42M s1 and R-LN-21M s1, at miniF2F Valid, seed 41 and budget 8, compared per item with zahedi's own baseline cells (solved, expansion, verified);
- (d) one timed search with F against K.

**Limitation (stated now; it goes into the report).**
1. **K was adopted before GPU parity was shown.**
2. **The primary endpoint is internally consistent.** Δ (student r2 − control r2), the McNemar test, the ≥ 3-of-4 rule and the C2 gate compare arms that are all scored with K. The parent reference is also re-scored with K.
3. **Comparability with C1, with the Programme C cells and with the C1 Euler parent re-scores rests on the zahedi validation.** C1b's absolute verified counts are reported as **not comparable with C1** if, on the 50 validation targets:
   - the verified count under K differs from the baseline by **more than 3 for either model**, or
   - the validation finds a **code fault** in K.

   In those cases cross-experiment numbers appear only with that label. The within-C1b comparison stands as above.
4. **A code fault qualifies point 2.** If the fault means K does not sample the trained model's distribution, the report states that point 2's comparison is between arms under a perturbed sampler.
5. **The report records:** the guard result, the start time of the first C1b job relative to the guard, and the validation aggregates.


**Amendment 1c closure note (29 Dec 2026, recorded by Science).** The guard passed before any C1b job started (Prover-Euler check-in 34): for R-LN-21M at r = 3, max |Δ logit| was 3.2e-5 with identical candidates. Zahedi's L40S validation (check-in 783, `d59985fb`) matched 100/100 `hwcmp50` outcomes, with Δ verified 0 for both models (D8-42M 7/7, R-LN-21M 9/9) and no code fault. A single paired search ran 1.38× faster. Neither non-comparability condition was triggered, so C1b's absolute counts are comparable with C1 and the Programme C cells.

### Amendment 1d (hardware and sharding only) — written 2026-12-29 22:28 CET, before any C1b round-1 data

Recorded by Science on owner decision `9d5a4c2c` (`notes_from_director/2026-12-29_c1b_rtx2080ti_offload.md`). At this time the latest Prover-Euler entry is check-in 36 (`64826660`, hedge plan only), and no round-1 search result exists.

**Changes (hardware and sharding only).**
1. **Pool search, student and control scoring, and the parent reference re-score may run on RTX 2080 Ti** (Euler `gpu.4h`, or `gpu.24h` for a piece that needs it), split into small pieces. Prover-Euler fixes the piece shape from measured rates.
2. **Unchanged:** the cached fp32 decoder K (`bc1824e9`), the seeds, targets, budget, rung L4, k, temperature, clock and tactic timeout. All design, endpoints, decision rules and the C1b budget are also unchanged.
3. **Queued RTX 4090 jobs stay as a claim-once race.**
   - Each piece is claimed exactly once, by the first job to start, through an atomic lock in the private workspace.
   - A job that finds its piece claimed exits without searching.
   - No (target, attempt, seed) is ever searched twice. Merged outputs have the current format.
4. **Fine-tunes stay on RTX 4090** (bf16 training).
5. **Fallback.** If 2080 Ti pieces fail for a hardware reason (memory, unsupported operation, fault), no more are submitted and those pieces return to the 4090 queue. Decoders are never mixed: every C1b search uses K.

**Records added to the per-item files and the report.**
- The **device class** of every search (2080 Ti, 4090) and its piece id.
- Per device class: the clock-stop fraction, tactic timeouts and infrastructure errors. A device class with a clock-stop fraction above 10% is flagged.

**Descriptive hardware check (not a gate).** `hwcmp50` (D8-42M s1, miniF2F Valid, seed 41, budget 8, decoder K) runs once on a 2080 Ti, alongside the pool. Per-item agreement (solved, expansion, verified) against the RTX 4090 and L40S references is reported as aggregates.

**Non-comparability rule, as in Amendment 1c point 3, applied to this check.** C1b's absolute verified counts are labelled **not comparable with C1** and the Programme C cells if either:
- the 2080 Ti verified count on the 50 targets differs from a reference by **more than 3**, or
- the check finds a **code or hardware fault**.

The within-C1b primary comparison then stands with this limitation:
- **Mixed hardware inside an arm is a stated limitation,** not a design change, because the race decides placement.
- The report adds a **sensitivity line:** Δ (student r2 − control r2) and its McNemar count, restricted to the targets whose two arms ran on the same device class. It is descriptive, and it is shown next to the primary.
- If the 2080 Ti check triggers non-comparability, the sensitivity line is reported for each device class separately.

**Amendment 1d, addition (training hardware) — written 2026-12-29 23:06 CET, before any C1b round-1 fine-tune result.** Recorded by Science on the director's addendum `7959be43` (`2026-12-29_c1b_rtx2080ti_offload.md`, "fine-tunes may race on RTX PRO 6000"). At this time the latest Prover-Euler entries are check-in 40 and the end-of-round job commit `c1e11bfa`. No round-1 fine-tune has produced a result.

1. **Fine-tunes and NLL jobs may also run on an RTX PRO 6000** (Blackwell, Euler `cuda13pr.4h`), as claim-once twins of the queued RTX 4090 jobs, using the pool's claim mechanism. The first job to start claims the fine-tune. Its twin exits without training.
2. **Unchanged:** the code, bf16, optimizer, learning rate, update count, data streams, seeds and the checkpoint-selection rule. Only the device class may change.
3. **One device class per round where possible.** Once a round-1 fine-tune runs on a PRO 6000, the rest of that round should prefer it.
   - **Pairing rule:** the student and control fine-tunes of the same (parent, round) should run on the same device class.
   - If they do not, that pair is flagged, and the report shows the primary with and without the flagged pairs (descriptive sensitivity).
4. **Records:** the device class of every fine-tune and NLL job, the final training loss and the post-pin NLL per fine-tune. The report states that bf16 training on different device classes is not bit-reproducible, so cross-device differences of the order of seed noise are possible.
5. **Fallback:** if the first PRO 6000 fine-tune fails for an environment or hardware reason, no more PRO 6000 twins are submitted, and the 4090 jobs stay queued.

Design, endpoints, decision rules and the budget are unchanged.

**Amendment 1d, addition 2 (training hardware: RTX 3090) — written 2026-12-30 00:22 CET, before any C1b round-2 fine-tune result.** Recorded by Science on director Addendum 2 `b9be801b` (`2026-12-29_c1b_rtx2080ti_offload.md`). At this time the latest Prover-Euler entry is check-in 45 (`64385d90`): the round-2 fine-tunes are queued with twins and none has produced a result.

1. **Round-2 fine-tunes and their controls may also run on an RTX 3090** (Euler `gpuhe`, Ampere, 24 GB, bf16), as a third claim-once twin next to the RTX 4090 and RTX PRO 6000 twins. The first twin to start claims the fine-tune and cancels its still-pending siblings. A failed winner releases the claim.
2. **Unchanged:** the code, bf16, optimizer, learning rate, update count, data streams, seeds and the checkpoint-selection rule. Only the device class may change.
3. **The pairing rule from addition 1 extends to three classes.** The student and control of a (parent, round) should run on the same device class where possible. A pair on different classes is flagged, and the report shows the primary with and without the flagged pairs. Round 1 trained entirely on RTX 4090. The report also gives the round-2 device class of every fine-tune next to round 1's.
4. **Records:** as in addition 1 (device class, final training loss and post-pin NLL per fine-tune), plus the race winner per fine-tune.
5. **Dependencies:** scoring and controls start once any one twin finishes. A cancelled sibling does not block them, and that is not a deviation.

Design, endpoints, decision rules and the budget are unchanged.
