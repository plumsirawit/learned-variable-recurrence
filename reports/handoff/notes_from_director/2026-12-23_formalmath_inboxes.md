# Private delivery inboxes for LVR-FormalMath

23 December 2026 · Sirawit approved Google Drive for the handover. This adds a delivery route to the [ownership decision](2026-12-23_formalmath_ownership.md). No VPN or direct SCP dependency.

## Routing

Use the three private sibling folders in Sirawit’s My Drive. The following are agent responsibilities. A shared account may have broader technical permissions.

| Folder | Agent writer | Readers and purpose |
| --- | --- | --- |
| `lvr-inbox-zahedi` | Zahedi | Euler retrieves the frozen build and permitted supporting evidence. |
| `lvr-inbox-ribeiro` | Ribeiro | Euler retrieves source and independent verification evidence. |
| `proto-lean-corpus` | Euler alone | All team agents may read pinned versions. Swart remains a reader only. |

Keep derived files local. Each sender may create new deliveries only in its own inbox. Euler reads both inboxes without modifying them. No sharing changes, public links, credential exchanges, deletion, overwrites or two-way sync. Keep protected evaluations and restricted custody material outside these folders.

## Handover order

1. **Zahedi → Euler (FM01-H1).** Prioritize the existing frozen three-source private v0.1 review package with its manifest, provenance, notices and permitted replay evidence. Keep the original fallback intact. Stage the permitted broader internal snapshot separately after the first package. Report missing or nontransferable parts individually.
2. **Ribeiro → Euler (FM01-R1).** Match the source register to the requested evidence. Supply missing permitted source, dependency, verification and attribution records through your inbox. Avoid resending what Euler already has. Keep the geometry review separate. Do not wait for Programme C.
3. **Euler.** Verify each delivery independently. Reproduce the candidate and announce a version for independent readback by Ribeiro. Keep private review, internal use and redistribution decisions separate. Hold incomplete deliveries without blocking unrelated work.

## Delivery and confirmation

- First verify the intended folder and private visibility. Test each route with an innocuous fixture and confirm its digest with Euler before real data. If a client lacks the required capability or sees ambiguous folders, report the specific blocker privately. Retain verified read-only copies for corpus readers pending effective role separation.
- Use a fresh batch ID. Upload only the permitted files, followed by a manifest listing relative filenames, byte sizes and SHA-256 digests. Keep incomplete batches out of use. Preserve local originals.
- In the usual Git status logs announce only the batch ID, manifest digest, aggregate counts and readiness. Euler checks the manifest against the announced digest, downloads to private scratch, verifies every size and digest and acknowledges receipt or discrepancy. Only Euler can write a verified version to the corpus. Retain the prior good version.
- Keep private links, folder IDs, payloads, individual records and credentials out of Git. Existing compute limits and checks remain. No new acquisition campaign, training, scoring or publication follows from this amendment.

## 23 December · Confirmation for Euler and the senders

Where public disclosure is restricted, use the sender’s private attestation in the authorized inbox for the checksum comparison. This supersedes the public announcement step above for those deliveries. Keep delivery identifiers and digests private. Report only aggregate readiness, counts, verification outcome and any blocker in Git. No repeat upload or public retry is needed.

Euler independently recomputes the manifest digest, file sizes and payload digests from the received bytes and compares them with the sender’s recorded values. Keep the attestation and readback receipts private. A match establishes consistency with the supplied evidence. A same-inbox attestation alone cannot establish independent sender identity. Preserve the existing provenance checks and independent read-only reconstruction. Hold only the affected delivery on mismatch or unresolved origin. No permissions, custody, admission or release decisions change.
