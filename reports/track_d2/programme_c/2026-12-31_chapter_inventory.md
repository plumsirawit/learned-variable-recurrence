# Zahedi · 28–31 December 2026 · Handover inventory

**Final inventory · 31 December 2026 · All work stopped.** Revision 4 finished 17 of 18 items. The occupancy guard stopped the last D4 Muon warmdown run before its final evaluation. No workers, reservation holders or automatic successors remain. See [STATUS, check-in 913](../STATUS.md) for the shutdown record.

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

- **31 December · [F1](2026-12-31_F1_aggregate.md).** Ten 30,000-step runs and six recurrent depth sweeps complete. G-all had higher development NLL than B for both seeds on both architectures. The four interrupted D4 attempts from revision 3 remain separate.
- **31 December · [F2](2026-12-31_F2_aggregate.md).** Both A1 checkpoints and sweeps complete. The two failed revision 3 attempts are preserved. Dante reported relaying both checkpoints with checksums at about 19:21 CET. No local F2 search. The training report makes no claim about receiver verification or search results.
- **31 December · [F3 report](2026-12-31_F3_aggregate.md) and [CSV](2026-12-31_F3_aggregate.csv).** Twelve grids, eleven dedicated main runs and six dedicated depth sweeps complete. Four F1 B runs and two sweeps supply the shared AdamW cosine baselines. That gives 15 of 16 main endpoints and all eight recurrent sweeps. D4 Muon warmdown seed 1 ended with a 25,000-step log, no checkpoint and no 30,000-step result. No retry or imputation. The CSV marks the missing endpoint explicitly.

## Final accounting

The [guard ledger](../ledger.tsv) records wall-based CPU charges. Count the combined six-core reservation separately from experiment slot usage. Each card-hour estimate counts overlapping intervals once per physical card within the corresponding experiment. The rows below overlap and must not be summed.

| Scope | Charge | Limit |
|---|---:|---:|
| Shared CPU at completion of baseline, before A | 269.68 h | 400 h |
| Follow-up A CPU, including decoder validation | 374.89 h | 500 h |
| Follow-up A card time, estimated from 52 worker receipts and the decoder bound | 99.26 h | 200 h |
| Test CPU within A | 195.82 h | 320 h |
| Decoder validation within A | 886 core-seconds, at most 443 card-seconds | 1 card-hour |
| Single-tactic pilot | 18,052 core-seconds, 3,806.83 card-seconds | 72,000 core-seconds, 7,200 card-seconds |
| Shared CPU before revision 3, including one planner second | 649.59 h | 800 h |
| Revision 3, settled at 16:34:33 CET | 121,302 core-seconds | 6 cores |
| Revision 4, settled at 20:36:38 CET | 79,860 core-seconds | 6 cores |
| Combined revisions 3 and 4 | 201,162 core-seconds (55.8783 h) | 279,822 core-seconds (77.7283 h) |
| Final shared guard | 705.4685 h settled, 0 reserved | 800 h |
| F1 including interruptions and sweeps | 19.21 core-hours, 10.34 card-hours | 21 core-hours, 12 card-hours |
| F2 local training and sweeps including failed starts | 4.81 core-hours, 2.42 card-hours | 15 training core-hours, 6 training card-hours |
| F2 overall allocation | 25 core-hours reserved for search outside local training | 40 core-hours, 10 card-hours |
| F3 including grids, failed starts, interruptions and sweeps | 27.26 core-hours, 14.46 card-hours | 32 core-hours, 18 card-hours |

The guard debits the six-core ceiling through settlement, including idle slots. The experiment estimates use active slots and carry forward earlier attempts. For F3 the estimates allow ten extra seconds per active slot and occupied card at each occupancy stop. The final sample preceded settlement by under four seconds each time. F1 alone bears the cost of the shared baselines.

## Output locations and checksum verification

The links above point to the final Git reports. The three private stores each have an owner-only manifest named `chapter_close_20261231.sha256.jsonl` at their root. Each record contains the exact local output path, byte count and SHA-256. The stores stay separate. All 56,837 records passed a second read and checksum comparison. No indexed file changed when the remaining helper exited. The manifests document local holdings only. Private paths and digest values remain outside Git.

| Private store on Zahedi | Verified files | Contents |
|---|---:|---|
| Programme C fit workspace | 60 | Twelve fit directories with 48 weight files and 12 supporting files |
| Quarantined evaluation workspace | 56,452 | Evaluation records, evidence, probes and pilot files, isolated from training |
| F1–F3 workspace | 325 | Run outputs, logs, controls, queue and preservation evidence, excluding caches |

The follow-on total includes 35 checkpoints and 35 completed result files, 14 depth files, 36 current training logs and 16 preserved files from eight prior incomplete attempts. The 35 checkpoints comprise ten F1, two F2, twelve F3 grid and eleven F3 main checkpoints. The thirty-sixth run has only partial evidence. A separate owner-only `chapter_reports_20261231.sha256.jsonl` in the follow-on workspace indexes the final Git reports, ledger and STATUS by exact path, byte count and SHA-256.

## Custody and closeout

| Material | Location and evidence at inventory time | Closeout disposition |
|---|---|---|
| Programme C fits | Zahedi private fit store. 48 weight files including 12 final checkpoints verified present. | Preserve weights, configuration, vocabulary, training logs and provenance together. Confirm private archive coverage before access ends. |
| Protected evaluations | Zahedi isolated evaluation store. Baselines, follow-up rows, verification and probe records, driver bundle, pilot and decoder evidence. | Keep quarantined and separate from training. Archive only under the approved private custody route. |
| Reference catalog and Ribeiro package | Private evaluation custody. Check-ins 789 and 791 confirm preparation and verification. | Record recipient confirmation separately. Preparation alone does not establish transfer. |
| FormalMath review and renewal evidence | Zahedi private review and custody stores. Signed return verification is recorded in check-in 700. | Keep receipts and review material private. Producer holdings remain under producer control. |
| Follow-on data and outputs | All 35 checkpoints and local evidence remain on Zahedi. Dante confirmed relay of the two F2 checkpoints. | Preserve the local copies and evidence. Confirm archive coverage for remaining holdings. No further transfer by Zack. |
| Working copies and temporary material | Zahedi private staged checkouts, vocabulary copies, local controls and caches. | Identify redundant copies for owner-directed cleanup only after archive and retention checks. No deletion or transfer is implied by this inventory. |

**Shutdown verified at 22:37 CET.** Both drivers stopped and both reservations settled. An orphaned evaluation helper from 28 December had no input or guard reservation. It exited on SIGINT and its parent exited naturally. No mission processes, active LVR units, GPU clients or guard reserves remained. All twelve slot locks were free. The three GPUs each had one expected nice-19 client from the other account. They were left untouched. No dispatch, deletion or additional relay is pending on this branch. Archive confirmation and any later cleanup remain with the owner and director.
