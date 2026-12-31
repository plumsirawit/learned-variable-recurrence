# Zahedi · 28–31 December 2026 · Handover inventory

**Interim inventory at 15:54 CET on 31 December.** Revision 3 was still running. Use the final shutdown entry in [STATUS](../STATUS.md) for settled totals, remaining jobs, relay confirmations and process checks. All private locations below are described by custody and purpose.

## Work and evidence

- **28 December.** Programme C completed the last of 12 authorized fits and verified all final checkpoints (check-in 545). [Pretrained evaluation](2026-12-28_pretrained_evaluation.md) began on the frozen checkpoints. The [guard amendment](2026-12-28_cpu400.md) covered the evaluation.
- **29 December.** All 48 miniF2F baseline cells finished at eight expansions (701). Valid had 1,005 cold verifications in 5,856 searches. Test had 947 in 5,856. PutnamBench stopped with 1,468 attempts and zero cold verifications. Use the partial combination counts in 769. Missing attempts are unscored. The [handoff](../ZAHEDI_HANDOFF.md) and check-ins 766–770 record the pause and migration.
- **29–30 December.** The single-tactic pilot yielded 90 cold verifications per arm in 488 paired Valid searches with zero discordances (782). Cached decoding matched all 100 outcomes, with one paired timing comparison (783). FormalMath work consisted of static reviews and aggregate readbacks, including 769, 782, 793 and 850. Check-ins 610 and 700 record the signed returns and their verification.
- **29–31 December.** Follow-up A repeated eligible searches from scratch at up to 32 expansions. miniF2F remained evaluation-only. Results are descriptive given potential training exposure. PutnamBench was excluded.

| Panel and search seed | Eligible reruns | Verified at 8 | At 16 | At 32 |
|---|---:|---:|---:|---:|
| [Valid 41](2026-12-30_followup_A_valid_41.md) | 2,394 | 495 | 617 | 737 |
| [Valid 42](2026-12-30_followup_A_valid_42.md) | 2,379 | 510 | 637 | 750 |
| [Test 41](2026-12-31_followup_A_test_41.md) | 2,401 | 480 | 599 | 702 |
| [Test 42](2026-12-31_followup_A_test_42.md) | 2,411 | 467 | 601 | 698 |

- **31 December.** [F1 revision 3 results](2026-12-31_F1_aggregate.md) cover six R-LN-inj runs and their sweeps. Check-ins 897–901 cover the two failed F2 runs, D4 stop, F3 dispatch conflicts, successor approval and verification. Revision 4 must preserve the original partial logs before it restarts unfinished work.

## Accounting through the pre-successor checks

The [guard ledger](../ledger.tsv) records wall-based CPU charges. Count the combined six-core reservation separately from experiment slot usage. Each card-hour estimate counts overlapping intervals once per physical card within the corresponding experiment. The rows below overlap and must not be summed.

| Scope | Charge | Limit |
|---|---:|---:|
| Shared CPU at completion of baseline, before A | 269.68 h | 400 h |
| Follow-up A CPU, including decoder validation | 374.89 h | 500 h |
| Follow-up A card time, estimated from 52 worker receipts and the decoder bound | 99.26 h | 200 h |
| Test CPU within A | 195.82 h | 320 h |
| Decoder validation within A | 886 core-seconds, at most 443 card-seconds | 1 card-hour |
| Single-tactic pilot | 18,052 core-seconds, 3,806.83 card-seconds | 72,000 core-seconds, 7,200 card-seconds |
| Shared CPU before revision 3 settles, including one planner second | 649.59 h settled | 800 h |
| Combined revision 3 and 4 reservation | One active revision 3 reservation at inventory time | 279,822 core-seconds, at most 6 cores |

The cumulative experiment limits are 21 core-hours and 12 card-hours for F1, 40 and 10 for F2, and 32 and 18 for F3. F2 training has at most 15 core-hours and 6 card-hours including prior attempts. Preserve 25 core-hours for search. Reconcile with the actual final charges of both invocations.

## Custody and closeout

| Material | Location and evidence at inventory time | Closeout disposition |
|---|---|---|
| Programme C fits | Zahedi private fit store. 48 weight files including 12 final checkpoints verified present. | Preserve weights, configuration, vocabulary, training logs and provenance together. Confirm private archive coverage before access ends. |
| Protected evaluations | Zahedi isolated evaluation store. Baselines, follow-up rows, verification and probe records, driver bundle, pilot and decoder evidence. | Keep quarantined and separate from training. Archive only under the approved private custody route. |
| Reference catalog and Ribeiro package | Private evaluation custody. Check-ins 789 and 791 confirm preparation and verification. | Record recipient confirmation separately. Preparation alone does not establish transfer. |
| FormalMath review and renewal evidence | Zahedi private review and custody stores. Signed return verification is recorded in check-in 700. | Keep receipts and review material private. Producer holdings remain under producer control. |
| Follow-on data and outputs | Director-relayed input copies and private run roots on Zahedi. At inventory time, six F1 and twelve F3 grid weight files, no F2 weights. | Recount after both drivers settle. Include completed checkpoints, result and depth files, prior partial logs, failure evidence, queue records and budget receipts. Dante owns checkpoint relay. |
| Working copies and temporary material | Zahedi private staged checkouts, vocabulary copies, local controls and caches. | Identify redundant copies for owner-directed cleanup only after archive and retention checks. No deletion or transfer is implied by this inventory. |

Before declaring shutdown, confirm no mission workers, helpers, remaining GPU contexts or active reservations, verify ledger settlements and record any unresolved archive or relay obligations. Keep independent users’ processes untouched.
