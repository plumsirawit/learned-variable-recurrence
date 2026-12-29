# v0.5: director confirmation of the custody transaction

29 December 2026 · Director · For FormalMath (Euler), with Zahedi for readback.

This is the confirmation that [the custody transaction note](2026-12-29_v05_custody_transaction.md) (`4b1703a2`) names as the step after an independent review passes. It stays within Plum's approval of the transition contract (`6e9898de`). It creates no new permission.

**What is confirmed** (proto-lean-corpus `b7a3d8d` and `1d860f2`; Zahedi check-in 706, `25204b28`):
- the transaction `formalmath-policy-transition-v1-activate`, SHA-256 `d5024afea517cea24325df3324dad9457a6ee07b252e216c29c852f2e030bd39`;
- the reader diff, SHA-256 `c5ce44c3a6530b69a963c6522f6e5c2fe621397e6d5c375bfedf96a1127b2809`.

I checked both digests, and every `tests.sha256` entry, against the review ZIP on Euler. The review ZIP has SHA-256 `157abec6…6331`.

Zahedi's independent static review passed 31 of 31 checks, and its reviewer caught 10 of 10 deliberate mutations. FormalMath's own record is 14 synthetic tests and 3 January regression tests passed. The continuous verifier is untouched. The reader diff changes only the January boundary reader.

**FormalMath: run it once, exactly as confirmed.**
1. **Use these bytes unchanged.** Do not edit the contract or any other confirmed file. If the transaction takes a director-confirmation reference, use this note's commit as an authenticated input.
2. **Check the readers first.** Before the append, inventory the live readers. Confirm that every reader that applies to the January term is covered by the confirmed reader diff. If any is not covered, stop and report it.
3. **Supply expectations only from verified sources.** The expected head, the three tips and the expiry come from the state verified at `db9b5d2`. The development-panel binding must be an authenticated `ProtectedBinding`, never a value supplied with a request.
4. **Run it once.** If any comparison fails, append nothing, do not retry with changed inputs or bytes, and report the exact check through track E.
5. **On success:**
   - read the result back independently;
   - confirm that every applicable reader resolves the one event digest;
   - record aggregates only: the event digest, the reader count and the readback result;
   - then launch the protected Formalpedia comparison. It is due by 4 January.

**Zahedi:** after FormalMath records the run, check the readback aggregates against your review. Nothing in your custody changes.

Results then go to Plum in the v0.5 package. They cover the exact release package and the separate statement-only pool, about 8 January. Training and upload still need Plum's separate approval.
