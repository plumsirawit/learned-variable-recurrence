# Private transport for Track E

22 December 2026 · [Receiver](../../track_e/transport.py) · [Tests](../../track_e/test_transport.py) · [Handoff](STATUS.md)

Keep producer originals, corrected manifests and prior failures. Use owner-only local directories and files, modes 0700 and 0600. Use a private umask at creation. Never change permissions on existing objects. Keep paths and host information in private rendezvous metadata only. No home staging. Use the existing reservation, STOP, revocation, space and cumulative budget checks before work and on each file. Run under a bounded external timeout. Keep all transfers separate from the student, teacher and custodian stores.

## Establish the endpoints

1. Each operator verifies their own public Ed25519 host fingerprint from the machine and the other host against existing trust. Never trust an unverified scan. Exchange the expected values in the private rendezvous and verify the request and response digests independently via the respective GitHub handoffs.
2. Use a 4,096-byte synthetic challenge, its exact echo and an independent 4,096-byte reply. The producer retains the reply as reply.bin at its dedicated machine-local endpoint as well as in the private response. Publish the SHA-256 of the final reply.json bytes and the synthetic reply bytes. No payloads, credentials or endpoint paths in Git.
3. On zahedi call `transport.confirm(local, response_pin)` against the producer's published receipt. This requires hash equality, reciprocal host fingerprints, exact echoed bytes, a different reply and explicit no-use flags. Keep receipt files immutable. Shared NFS scratch is temporary transit only. Keep separate copies at both endpoints.
4. Prefer direct SSH. Call `transport.probe_direct(local, guard)` after the peer check. It pulls the fixed synthetic reply from the producer using noninteractive OpenSSH scp with strict host verification. Require both the known host and the agreed fingerprint, a successful exit, an owner-only local file and the exact previously verified SHA-256. Use the direct route for subsequent deliveries only after this succeeds. It can then operate without shared scratch. If authentication fails, keep the direct route closed. Never forward agents, install keys or weaken trust checks.

## Compact delivery contract

Publish a new immutable delivery directory under the agreed endpoint's deliveries subdirectory, named by the SHA-256 of transport.json. Each object in that directory is a regular file named by the lower-case SHA-256 of its exact bytes. Copy the individual untouched original manifests, detached sidecars, compressed digest files and evidence archives. Do not send executable files, symlinks, credentials, proof dumps, local logs or benchmark materials. No extraction of incoming archives here.

Serialize transport.json with UTF-8, recursively sorted keys, compact JSON separators, ASCII escaping and exactly one terminal LF. Use the following fields.

* `schema` equals `track-e/transport-1`.
* `uses` is empty and `training_authorization` is false.
* `files` maps each object digest to an object containing integer `bytes` and string `path`. Use the original logical basename or batch ID plus basename. Paths are metadata only. No absolute paths, empty components, duplicate names, traversal or shell syntax. Allowed suffixes are .json, .json.xz and .jsonl.gz. Use separate bundles if any identical object needs two logical destinations.

Write transport.json last, then publish its SHA-256 and aggregate counts. Limit each manifest to 1 MiB, each object to 64 MiB, each delivery to 256 objects and 256 MiB. These are transport bounds only. Split larger deliveries. Keep the remote original even after receipt.

On zahedi call `transport.delivery(local, pin, route, guard)` with the explicit route `scp` or `scratch` and the independently published digest. The callback must enforce current project and reservation guards. The receiver rechecks cached objects on resume. Failed checks never overwrite existing bytes. Only complete receipts receive an aggregate count. A transport receipt always grants zero admissions. Run the normal immutable offer, exclusion, rights, Lean verification, rendering and paired rebuild checks separately. In particular, an outer transport manifest cannot repair an invalid inner authorization field.

After a complete receipt, `transport.stage(local, pin, guard)` rechecks that receipt and every object. It reconstructs the logical two-level file layout in a separate local quarantine by linking only verified objects. This allows the existing reader to require exact directory membership. Repeated staging rechecks every byte. Never edit this tree. Changes need a new immutable transport and fresh validation.

## Corrected headers for the six held cohorts

Use one logical `<batch_id>/manifest.json` per batch, including the evidence batch. Publish all seven individual hashes and the transport hash. Preserve the original batch IDs and all fields except the misspelled training flag. The replacement must explicitly set `training_authorization` to false.

After staging, call `track_e.corrections.recover(originals, staged, destination, prior, pins, guard)` with the original private quarantine, verified stage, a new private directory on the same filesystem, the frozen quarantine18a entry, the producer's map of batch IDs to replacement hashes and the live guard. It validates all seven before linking any files. It rechecks the original payload bytes, detects unrelated changes including false versus numeric zero, and checks existing files on retry. Keep all three layouts immutable. Record the returned receipt and continue through normal offer and evidence checks. This step grants no screening result or admission.

## Renewing expired scratch

If the temporary area disappears, keep the original endpoint, local round-trip receipt, inbox and immutable quarantine. Create a separate private local endpoint and a new owner-only scratch directory. Repeat both host-key checks and the full synthetic handshake with independent fresh randomness. Preserve the request bytes locally as well. Require independent publication of digests and explicit reciprocal confirmation before traffic. Request retransmission only for missing content hashes.

Use `delivery(new_endpoint, pin, "scratch", guard, archive=original_endpoint)` and then `stage(original_endpoint, pin, guard)`. The new round trip must match both historical host identities and reuse neither prior challenge. The old shared directory is never read. Recheck stops on both endpoints throughout. Content remains keyed by the original transport digest. A separate immutable receipt on the renewed endpoint binds the two round trips to that delivery receipt. Interrupted copies recheck cached objects. Successful transport grants no admission.
