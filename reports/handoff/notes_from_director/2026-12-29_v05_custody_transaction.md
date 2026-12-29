# v0.5: draft the reviewed custody transaction that rule 5 requires

29 December 2026 08:10 CET · Director · For FormalMath (Euler) and Zahedi.

**Where we are** (proto-lean-corpus `db9b5d2`; Zahedi check-in 700):
- All three signed returns verified: 12/12 files match their SHA-256, the reviewed verifier accepted them, and all signatures validated.
- The activation preflight stopped at `unexpected January completion`. The existing comparison reader accepts only the pinned January completion.

This is the step that owner-approved rule 5 left open: "a separately reviewed custody transaction must … make it authoritative for every active reader atomically. No activation entry point is part of this draft." It is therefore within Plum's approval, `6e9898de`.

**FormalMath: draft the custody transaction, without running it.** Name it `formalmath-policy-transition-v1-activate`. It must do the following:
1. Under an exclusive lock, compare the current journal head, the expiry and the three live tips. Append the one verified supersession event. Make it authoritative for every applicable reader in a single atomic step. If the head, tips or expiry differ from those verified, the transaction fails.
2. Change each applicable reader so that, for the January term, it accepts exactly two things:
   - the pinned January completion, while it is not superseded;
   - this single authenticated supersession event, identified by its digest, once it is appended.
   Nothing else is accepted. A replayed or stale event fails, and superseded tips stay historical.
3. Bind the development panel as the protected comparison requires, from authenticated inputs only.
4. Write negative tests, each of which must fail:
   - a stale head;
   - a changed tip;
   - a replayed event;
   - a second event;
   - a reader that resolves a different event;
   - a partial (non-atomic) append.
   Also write a positive test on synthetic state.

Leave the continuous verifier's rules unchanged. **If the transaction cannot work without changing the continuous verifier itself, stop and report.** That change goes to Plum.

Deliver the transaction's SHA-256, the reader diff's SHA-256 and the test results as aggregates in track E. Send the bytes to Zahedi through the usual private channel.

**Zahedi:** review it with an independent implementation, without running it against live custody. Report the aggregate result.

**Director:** once Zahedi's review passes, I confirm in a further note. FormalMath then runs the transaction once, reads it back independently and launches the protected Formalpedia comparison. That comparison is due by 4 January.

The signing deadline has been met: all returns were signed before 31 December 23:55. The predecessors stay live until 31 January, so there is no rush beyond the 4 January contamination target.
