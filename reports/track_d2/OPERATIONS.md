# Execution and autonomy · 21 December 2026

## Live work at 19:20:05 UTC

No persistent D2 worker was active at the 19:04 check. Two transient user services now process actual training-side evidence on zahedi. [Aggregate command](../../track_d2/operations.py) · [Pins and pilot receipts](production.json) · [Costs](ledger.tsv) · [E handoff](https://github.com/plumsirawit/learned-variable-recurrence/blob/c20996f/reports/track_e/STATUS.md)

| Service | Elapsed | Progress | CPU seconds / charged memory | Automatic next work |
|---|---:|---|---|---|
| Proof search | 3m41s | 156 / 2,618, shard 3 of 41 | 1,493.85 / 1,406 MiB | Complete shard 3, shards 4–41, reconcile checksums and stop |
| Alternative audit | 41s | 128 / 2,618, 2 complete shards | 7.20 / 422 MiB | Consume each complete shard, seal private manifest and stop |
| GPU | inactive | Two pilots finished | GPU 2 released | None queued |

10 paired alternatives, 144 unsuccessful searches, one reference hold and one worker hold. Nine alternatives in the first two complete shards differ from their original answers after whitespace normalization. They total 18 answer BPE positions. These share existing problems. No new family, transition or approved training byte. Active totals stay at 2,194,664 dense positions and 16,493 whole proofs. The outstanding Volume and Incidence handoffs are described in [supply](SUPPLY.md).

From the 92 new commits in 221 seconds, completion projects to 20:58 UTC, with the auditor following by roughly ten seconds plus validation. Long Lean calls and slow final items per shard make this uncertain. Both services stop by 21:40 UTC plus up to five seconds for termination. Unfinished items remain pending. The eight-core search and single-core auditor together can charge at most another 21.1 CPU hours from this observation. Total metered and allowance entries were 71.63 hours rounded up against 100. Separate memory limits are 48 and 8 GiB. No GPU access in either service.

## What persists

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
