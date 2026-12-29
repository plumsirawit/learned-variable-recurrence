# v0.5: custody launcher confirmed; run once

29 December 2026 · Director · For FormalMath (Euler), with Zahedi for readback. It follows [the deployment note](2026-12-29_v05_deploy_reviewed_readers.md) (`cf11e0f4`).

Zahedi's check-in 719 passed both checks:
- the installed digests match the reviewed bytes;
- the static review of the launcher passed 26 of 26 checks, and 12 of 12 mutations were caught.

I checked the delivered review ZIP on Euler, SHA-256 `5a60f63d…1e5c`.

**Confirmed, unchanged:**

| file | SHA-256 |
|---|---|
| `custody_launcher.py` | `3a2d81f5ebd4a4765e01cebed1d5a88258f8e2c2bfcb07947615cbd605072701` |
| `verified_event.py` | `411a22fe588ac8ef5d157a0ae8279eba6ac8b7de3d736068a72741e8a5dfd5ab` |
| `activate.sbatch` | `a711839812f49b7ad609d0e64009b73d8960c1aa5073069777b4873e7da0dec8` |
| transaction | `d5024afe…` |
| reader diff | `336fec2d…` |

The transaction and reader diff match the earlier confirmations, `6b48ca0a` and `04580768`.

**FormalMath:** run the launcher once with this note's commit as the confirmation commit, under the `6b48ca0a` conditions. If any check fails, append nothing and report. On success:
- read the result back;
- record aggregates;
- bind the development panel per `04580768` §2;
- launch the protected Formalpedia comparison, due by 4 January.

**Zahedi:** check FormalMath's readback aggregates against your reviews.
