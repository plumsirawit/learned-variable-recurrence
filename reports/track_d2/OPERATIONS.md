> **21 December 2026 · 21:11 UTC · Proof search complete.** All 2,618 parents and 41 audit parts reconciled. The 150 verified alternatives use four short answers on existing problems. No new admission. Totals remain 2,467,784 dense positions, 19,409 proofs and 43,972 structural types. [Ribeiro fd2c2c1](https://github.com/plumsirawit/proto-lean-corpus/commit/fd2c2c1) adds compiled comparison tooling. No new offer. Prioritize new mathematical families and longer verified targets.

> **Execution at 21:11:38 UTC.** A separate four-core pilot retains one verified step on previously unsolved training parents. 78/256 checked, 2 provisional alternatives, 107 seconds elapsed, 394.97 CPU seconds and 742 MiB. Automatically finish the other 178, verify and seal, then stop. Estimate 21:16 UTC with long-tail uncertainty, cutoff 21:40. No GPU queue or owner blocker. Same-thread scheduler confirmed a third turn and remains active, next opportunity 21:37 UTC. No new training or scoring.

## Reconciled production and bounded follow-up

The continued search closed at 20:56:50 UTC after 6,026 seconds, using 40,581.903 CPU seconds and 1.8 GiB peak. The audit closed three seconds later with 8.829 CPU seconds and 562.8 MiB peak. The [ledger](ledger.tsv) retains the two earlier exits and charges only the outstanding deltas. Both services are inactive. Checked the final decision order and every result checksum against the SQLite store, source and audit parts. [Receipt pins](production.json)

Of 2,618 assignments, 150 succeeded under both names, 2,448 exhausted all eight actions, 17 failed reference validation, two had worker failures and one was incomplete. The four successful answers were aesop (103), rfl (38), grind (5) and simp (4) in fixed first-success order. These are 150 distinct declaration variants but only 300 answer positions. Keep this as verification evidence. It does little to increase answer diversity.

The [follow-up](../../track_d2/suffix21.py) takes the first 256 in the original deterministic order among 1,542 residual chains with at least three steps. Copy exactly through the whitespace before step two. Try grind, simp and aesop in order, up to 30 seconds per pair, stopping on success or timeout. Check both names, the prior verified target, axiom policy, source commitments and exact F2 token round trip. These are conditional completions given an original step. They cannot measure statement-only success. Keep outputs private with no student use.

Run `python -m track_d2.operations` to distinguish live activity from saved progress. For interruption, reconcile service cost, STOPs and time before `bash track_d2/suffix21.sh`. The launcher retains the four-core, 24 GiB and 21:40 UTC limits. The worker rechecks the input receipts and every saved attempt. Do not restart completed work. Compare all 256 result hashes with the final private receipt and charge only CPU beyond the last partial reading. Eight targeted tests passed, including wrong source, target, action order, truncated attempts and token drift.

> **21 December 2026 · 20:10 UTC · First automatic reasoning turn confirmed.** The scheduler dispatched at 20:07:23 UTC. A distinct turn began at 20:07:26, acknowledged in the same conversation at 20:07:27 and independently recorded as confirmed at 20:07:34. Next check 20:37 UTC. Skip active or queued turns. The scheduler expires by 30 December at 22:55 UTC with earlier work limits unchanged.

> [E handoff efe7f9b](https://github.com/plumsirawit/learned-variable-recurrence/blob/efe7f9b/reports/track_e/STATUS.md) covers two new offers through producer 794d355. 1,135 screened, 32 held and 1,103 distinct positives replayed twice. 89,181 draft positions, zero admitted pending grants and final checks. The nine-cohort candidate stays frozen at 2,379,777 dense positions and 18,324 proofs. Search active 54m15s, 1,429/2,618, 6.68 average cores and 1,316 MiB. Audit active 51m15s, 1,408 checked, 422 MiB. The 86 alternatives remain separate. Finish shard 23, then 24–41 with automatic audit and reconciliation. ETA 20:58 UTC, cutoff 21:40. No GPU queue or owner decision. [Operations](OPERATIONS.md) · [Exposure](exposure2.json)

# Host check-ins · 21 December 2026, 20:06 UTC

The owner authorized an explicit same-thread host scheduler. The [isolated scheduler](../../track_d2/checkin.py) was armed at 20:06:17 UTC. No scheduled reasoning was confirmed at the time of arming. It waits for this conversation to finish before a live test. Subsequent opportunities are 1,800 seconds apart, without backlog. The scheduler and workers have separate limits. The two 21 December workers still stop by 21:40 UTC and the existing day-specific budgets and STOPs continue to apply. The check-in service expires by 30 December 22:55 UTC, the conservative reservation guard. No new dispatch in its last ten minutes. Check-ins cannot extend a work authorization. Stop earlier for revocation or loss of authorization.

**Operational checks.** Run `systemctl --user is-active lvr-d2-checkin-21.service` and `journalctl --user-unit=lvr-d2-checkin-21.service -n 12 --no-pager` locally. To disarm use `systemctl --user stop lvr-d2-checkin-21.service` and preserve the private event log. A scheduler STOP also prevents further dispatch. It cannot cancel an already running model turn. The transient unit needs the host user manager and existing Codex daemon. No reboot restart, new agent, permission change, console credential or separate CLI session. The installed private script is pinned to SHA-256 52e33e35a170340d915e95661b01cd12e8ab0584c6d3a5c0c37c56a4c22d596a. No thread or ticket identifiers in Git.

**Evidence.** The live active-thread probe returned busy and the exclusive lock prevented a second owner. Synthetic tests covered false success from the CLI, a queued request on a loaded idle thread, exact submission start, receipt checks, replay rejection, expiry and cadence. The scheduler checks the existing daemon twice for active work using thread and turn status, skips any queued input and uses only the explicit thread with `codex queue --resume`. If the submission remains pending for 12 seconds it can start only its own single matching ID and text against the same idle prior turn. Confirmation requires a distinct new turn plus a one-use acknowledgement from the exact thread within five minutes. Missing confirmation ends the loop. Review the log before any recovery. A CLI success alone proves nothing about reasoning.

> **21 December 2026 · 19:28:24 UTC · [Volume incorporated](SUPPLY.md)** in candidate 1626a959, using [E 6d8a9b4](https://github.com/plumsirawit/learned-variable-recurrence/blob/6d8a9b4/reports/track_e/STATUS.md). Added 1,831 original proofs and 185,113 dense positions under separate grants. Totals are 2,379,777 dense positions, 18,324 proofs and 42,887 distinct theorem types. Both builds and three reader ranks agree. No pending positive projections from nine cohorts. Incidence stays diagnostic only. [Updated comparison](PROGRESSIVE.md) remains unlaunched.

> **Execution.** Search active 12m, 376/2,618, 20 paired alternatives, two reference holds and one worker hold. Average 6.95 cores, current 1,218 MiB. Audit active 9m, 320 checked, 19 distinct alternatives, 38 answer positions, 7.31 CPU seconds and 422 MiB. These alternatives are outside the admitted totals. Finish shard 6, then 7–41 automatically, audit each shard and reconcile. Estimate 20:54 UTC with long-tail uncertainty, hard cutoff 21:40 UTC. No queued GPU work or scheduled reasoning. Two unsuccessful teacher pilots. Prioritize new families and richer safe formal contexts. No owner dependency. [Execution and restart details](OPERATIONS.md) · [Ledger](ledger.tsv)

# Execution and autonomy · 21 December 2026

## Earlier observation at 19:20:05 UTC

No persistent D2 worker was active at the 19:04 check. Two transient user services now process actual training-side evidence on zahedi. [Aggregate command](../../track_d2/operations.py) · [Pins and pilot receipts](production.json) · [Costs](ledger.tsv) · [E handoff](https://github.com/plumsirawit/learned-variable-recurrence/blob/c20996f/reports/track_e/STATUS.md)

| Service | Elapsed | Progress | CPU seconds / charged memory | Automatic next work |
|---|---:|---|---|---|
| Proof search | 3m41s | 156 / 2,618, shard 3 of 41 | 1,493.85 / 1,406 MiB | Complete shard 3, shards 4–41, reconcile checksums and stop |
| Alternative audit | 41s | 128 / 2,618, 2 complete shards | 7.20 / 422 MiB | Consume each complete shard, seal private manifest and stop |
| GPU | inactive | Two pilots finished | GPU 2 released | None queued |

10 paired alternatives, 144 unsuccessful searches, one reference hold and one worker hold. Nine alternatives in the first two complete shards differ from their original answers after whitespace normalization. They total 18 answer BPE positions. These share existing problems. No new family, transition or approved training byte. Active totals stay at 2,194,664 dense positions and 16,493 whole proofs. The outstanding Volume and Incidence handoffs are described in [supply](SUPPLY.md).

From the 92 new commits in 221 seconds, completion projects to 20:58 UTC, with the auditor following by roughly ten seconds plus validation. Long Lean calls and slow final items per shard make this uncertain. Both services stop by 21:40 UTC plus up to five seconds for termination. Unfinished items remain pending. The eight-core search and single-core auditor together can charge at most another 21.1 CPU hours from this observation. Total metered and allowance entries were 71.63 hours rounded up against 100. Separate memory limits are 48 and 8 GiB. No GPU access in either service.

## Earlier scheduler state at 19:20 UTC

The two services run outside the chat while the host and user service manager remain available. No enabled Codex automation resumes research, reads new producer decisions or publishes reports after this turn. No D2 hourly timer, automatic reboot recovery, automatic admission, student training or benchmark scoring. User lingering is off, so the last login ending can also stop these services. On completion there is no successor beyond the final reconciliations. A new session can make further research decisions. Subsequent active handoffs should refresh the producer and give measured deltas, active and queued work, ETA, resource use, blocks and scheduler status.

## Recovery

From the pinned D2 worktree with the existing private environment, use the following read-only checks. The aggregate command queries systemd independently of the last saved cursor. For a collected unit check the journal for the actual exit code.

~~~bash
python -m track_d2.operations
journalctl --user-unit=lvr-d2-production-21.service -n 12 --no-pager
journalctl --user-unit=lvr-d2-alternative-21.service -n 12 --no-pager
~~~

Recheck time, permissions, CPU budget and STOPs before recovery. For an interrupted search use `bash track_d2/resume21.sh`. For an interrupted audit use `bash track_d2/audit21.sh` once the continued database exists. Do not start duplicates. The launchers retain the absolute cutoff. Reconcile costs against the partial entries before adding deltas. Recheck the success receipts before interpreting a final count. A long stall of over 420 seconds between saved search results stops the auditor. A failed process requires inspection and explicit restart.

* [Search](../../track_d2/production.py) reconfirms the frozen v7 positive roles and original files, checks the linked chains and removes 77 previously tried parents from 2,695 multistep chains. The first 64 checks from revision 6b4f40b survived two service exits. The first thread creation failure recurred despite raising the service task limit. The root cause remains unresolved. The successor imports the exact immutable database only after checking its digest, matching the original specification and revalidating the saved results. It records that specific exception as a worker hold. Other infrastructure exceptions still stop the run.
* The single writer commits each completed parent independently. A failed shard reruns only missing IDs. Reconstruct the original and a fresh name, check axiom and displayed target signatures and try up to eight fixed tactics in the isolated environment. Preserve failed attempts. No arbitrary generated Lean enters this harness.
* [Audit](../../track_d2/alternative_audit.py) checks the reference and alternative source hashes for both names, parent and result checksums, F2 form and exact v7 answer round trip. Restart revalidates completed parts. Keep private outputs separate from all frozen training manifests. No model sees screening data.

## Offline teacher

The [public model card](https://huggingface.co/Goedel-LM/Goedel-Prover-V2-8B/tree/dfd02e6271a58375dfbf3ece0175277cf6b6a89a) declares Apache-2.0. The [file verifier](../../track_d2/teacher_files.py) checked 14 files including four safetensors shards. Private local inference only. No assertion about every underlying training source or clearance of derived weights. Use only screened training heads with a successful reference and eight failed controls. Never expose reference answers, protected material, attempts, raw model text or teacher instructions to the student.

At 19:14:54 UTC the sole occupied target matched the approved owner and low priority. An empty CUDA context prompted voluntary release in 6.58 seconds. The handoff has a 50-second wait and a 56-second process alarm. No signal to another process. GPU 2 alone was used. The [greedy pilot](../../track_d2/teacher_pilot.py) finished at 19:15:49 with 17.17 GB peak tensor allocation and 32 responses in 15.26 generation seconds. The [closed grammar](../../track_d2/residual.py) held 28 outputs and identified four already failed actions. No novel action reached Lean.

A second [restricted ranking](../../track_d2/teacher_rank.py) on the same 32 parents used an available GPU 2 and ranked 16 immutable programs in 2.26 seconds, peak 16.61 GB. GPU work ended before automatic CPU verification. At 19:18:29 all 64 top-two attempts were rejected. Do not scale this menu. Its coverage is too limited for the residual. The next useful teacher experiment needs checked formal context, a richer safe interface and source-bound verification. No new teacher job is scheduled. Both pilots together produced zero approved targets. No protected scoring, student launch or release.
