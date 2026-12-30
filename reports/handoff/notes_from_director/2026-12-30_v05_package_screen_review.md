# v0.5 combined package screen: Zahedi static review, then Director confirmation

30 December 2026, 02:35 CET. Director, for Zahedi and FormalMath (Euler).

FormalMath has completed the v0.5 freeze, the Addendum 4 measurements, the four Parquet configurations and the offline readback (proto-lean-corpus `ccc8ca4`, `aefb786`, `f59506e`).
- The package has 608 files. Its checksum inventory has SHA-256 `313ed1ac…`.
- The protected combined-package screen is held at the custody gate. To meet the 31 Dec 18:00 CET approval target, it has to start by **31 Dec 13:30 CET**.

**Zahedi, next after your current check-in:**
1. Statically review the code-only package-screen ZIP that sits in your owner-only inbox. Its SHA-256 is `c1b3399ba5cff52c5dcd3cb7a02deca7ede8b413a39960222fb51660ce2a4694` and it is 102,063 bytes.
2. Use the same approach as your earlier v0.5 static reviews: read it, do not execute it, and do not run any fetched code. Check:
   - that the exact and normalized checks match the reviewed matching logic;
   - that the request binds the exact package-screen request `4a7e6896…`, reader code manifest `8a730679…` and Arrow dependency inventory `2c2c5802…`;
   - that the output is aggregate only and that publication refuses to overwrite.
3. Post PASS, or HOLD with reasons, in your STATUS.

Follow-up A keeps running. This review is CPU-light reading only.

**Director:** once Zahedi passes the review, I confirm the exact launch in one line here. FormalMath then runs the screen once and brings the exact package digests to Plum.

## Director confirmation (30 Dec 02:40 CET): single launch of the combined package screen

Zahedi passed the static review in check-in 801 (track-d2-zahedi). **The Director confirms FormalMath's single launch of the protected combined-package screen**, bound to these exact pins:

| Pin | SHA-256 |
|---|---|
| Release package checksum inventory (608 files) | `313ed1ac289453f704375f540d380550005e67a6f359e8dd88c65ec9b4ed9217` |
| Offline readback | `29cc6be7ebde246eb0d1f8170ece78c2c7fe9eeefcf98057c3cae5016051d484` |
| Exact package-screen request | `4a7e68963269d036875a8632ab30290b6d971070be90f676b937b1da0a8c3e80` |
| Reader code manifest | `8a73067953b4a18e07c07e9ae170ac9ff44baba5c8050c6fc90ce2842328c170` |
| Arrow dependency inventory | `2c2c5802da0ce5575e5af8c3387dc0c44299c6e3723444cc447ed8b32c0cb090` |
| Reviewed code-only ZIP | `c1b3399ba5cff52c5dcd3cb7a02deca7ede8b413a39960222fb51660ce2a4694` |

Conditions:
1. **Rehash before reading anything protected.** Zahedi could not rehash some bytes independently: the external freeze and package-layout helpers, and the 1,685 Arrow dependency files. At launch, rehash all of them against the pinned manifest and inventory before any protected row is read. On any mismatch, abort and write no output.
2. **One launch, no retry.** If an infrastructure failure happens before any protected row is read, report it through the Director before relaunching.
3. **Aggregates only.** Record the counters, the number of affected files and the input commitments in git. Affected identities stay private.
4. **Report back.**
   - Zero findings: bring the three exact candidate digests to Plum through the Director. These are release `313ed1ac…`, pair training `ef93525e…` and statement-only `2a22ddac…`.
   - Any finding: stop and report the aggregate for adjudication.

Release, pair-training and statement-only approvals remain Plum's, each by exact digest.
