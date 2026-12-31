## Current check for the untrained v6 inventory

Use the guarded private environment described below. On the authorized date, use `python -m track_d2.value_verify` from the D2 worktree for a read-only check. Compare with [the aggregate receipt](syntax_verify.json). This requires both complete immutable candidate stores, v5 and its extra package, original assignments, private checks, operator-boundary receipts and restored tokenizer ancestry. It re-encodes every example, tests all three rank cursors in one process, and never opens a model image. A receipt mismatch or missing input is a stop for this procedure. No recovery from a historical pack with the wrong label split. See [construction](SYNTAX.md) for empty output stores. Neither path authorizes training or release.

> **Historical v4 runbook.** Use [syntax-confirmed v6](SYNTAX.md) for the active candidate and [the amendment](AMENDMENT.md) for rights. Retain historical build order for evidence only. Discontinue origin-only investigations.

# Reproduce the untrained v4 candidate

**Scope.** Private zahedi evidence under the current owner authorization only. The public repository contains code and aggregate checksums. It cannot reproduce a private assignment, grant register or excluded-family decision from public sources alone. Restore the pinned private evidence first. Do not open any protected panel, pull unreviewed labels, fit on earlier token streams or load any old weights. No campaign or evaluation is authorized by this procedure.

## Read-only check

Use the checked-in code on `track-d2-zahedi` with a clean working tree. The [environment audit](../evidence/audit.json) is historical. The reconciliation here used CPython 3.12.3, torch 2.16.0, tokenizers 0.23.3, NumPy 2.3.5 and Lean 4.37.0-rc2 from the existing private environment. The [runtime verifier](../../../track_d2/replay.py) checks the Lean executable, manifests, Mathlib object, search path and dependency revisions. It does not recompile all dependencies or validate every object. Use only the trusted installation.

Activate the private D2 environment, change to the repository root and ensure the pinned private storage is mounted. In bash, run the following commands on available assigned CPU cores. `N` is derived from the private D2 root. The local guard limits the night experiments to this host and date, retains a free space reserve, and honors STOP and revocation markers. Stop on any mismatch. Future authorized work needs a fresh dated guard. Never bypass one.

```bash
set -eu
umask 077
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=8
export CUDA_VISIBLE_DEVICES=""
N=$(python -c 'from track_d2.night import active, OUT; active(); print(OUT)')
python -m unittest track_d2.test_system track_d2.test_ready track_d2.test_review \
    track_d2.test_f2 track_d2.test_release track_d2.test_demo track_d2.test_night \
    track_d2.test_data_recovery
timeout 180 python -m track_d2.v4_audit
```

Compare the emitted JSON structurally to [audit4_amended.json](audit4_amended.json). The [former version](audit4.json) predates the amended weight disposition. The check binds the [published index](../lineage.json) to source and pack manifests, checks paired directory contents, verifies every main record and label mask and reconstructs both projected views. Each of 65 simulated single-ancestor revocations must block its affected pack. No rerun of historical code, no training, no opening model checkpoints. This check alone cannot certify unreported upstream contributions, hidden benchmark overlap or release rights.

## Reconstruction in a fresh private store

Preserve the existing roots. The programs use exclusive creation. The following is the **build order**, for a separate empty output store with the same trusted inputs and approved guard. Never rerun an output-producing command in place, replace an expected digest after a mismatch or remove evidence to clear an occupied destination.

1. Restore the pinned assignment register, grant and notice evidence, accepted training file inputs and compatibility receipts. Historical typed, project, fresh, stable proof and chain records serve as eligibility keys only. Their pins are checked by [release_v4](../../../track_d2/release_v4.py), [proof_gate](../../../track_d2/proof_gate.py) and [projection](../../../track_d2/projection.py). Preserve the underlying non-release material in quarantine. Missing evidence means hold.
2. Use the isolated metadata and archive stores described in [ARCHIVES](ARCHIVES.md), the [snapshot list](snapshots.json) and the current pinned runtime tree. The public fetch selects only revision IDs. Do not query the network with assignment membership. The source readers must stay local. Require matching `credit_all` and `credit_repeat` from `track_d2.credit_history`, followed by matching `historical_a` and `historical_b` from `track_d2.witness_review`. The early sighting pilot did not admit examples.
3. Run the paired builds. Compare [sources](sources4.json), [manifest](green4.json), [census](verify4.json), [views](views4.json) and [projection check](view_check.json). The first two creation commands for each suffix rely on the independent archive review and the pinned eligibility receipts. The projection uses the admitted primary copy with the same checksums.

```bash
for suffix in a b
do
    timeout 550 python -m track_d2.release_v4 "v4$suffix"
    timeout 410 python -m track_d2.green_pack "$N/v4$suffix" "$N/green4$suffix"
    timeout 270 python -m track_d2.green_verify "$N/v4$suffix" "$N/green4$suffix"
done
for suffix in a b
do
    timeout 370 python -m track_d2.projection "views_$suffix"
done
timeout 290 python -m track_d2.check_projection
timeout 180 python -m track_d2.v4_audit
```

4. On an empty recovery destination, `python -m track_d2.data_recovery` followed by `python -m track_d2.recovery_check` should reproduce the [loader replay](RECOVERY.md). Use external timeouts of 600 seconds for each. Never treat a data cursor as permission to resume a model. Keep the action stream separate. The proof view is already present in the full package.
5. On interrupted or divergent work, preserve partial files, job logs and timings. Verify the upstream inputs and guard first. Roll forward under a new immutable identifier with a separately reviewed mapping and budget. A change of policy, attribution, tokenizer, compiler, source, assignment or layout requires a new review of every descendant. No automatic promotion from E or previous approvals.
