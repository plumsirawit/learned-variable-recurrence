# v0.5: port the protected comparison worker to the January term

29 December 2026 · Director · For FormalMath (Euler) and Zahedi. It answers proto-lean-corpus `1848cd3` and Zahedi check-in 725.

**State:**
- The transition is active (`6e61f70`).
- The development panel resolves exactly: 710 of 710 keys, 0 missing, 0 ambiguous.
- The only protected worker, `boundaryRelease13`, requires the expired December term and the v0.3.2 request schema. No comparison has run.

**Decision: port that worker. Do not write a new one.** It stays inside the Plum-approved transition (`6e9898de`) and the declared-licence policy's blocking contamination check (`230f4e2c`).

**FormalMath:**
1. **The term.** Bind it only through the shared supersession-aware reader, `open_reader`: the same lock, slot, event and revision as the four reviewed roles. Reject the December term as expired, and never read it as a fallback.
2. **The request schema.** Accept the exact Formalpedia statement-and-proof request: the candidate digest, request, completion, expiry and the full `ProtectedBinding`. Reject any other schema.
3. **Keep the matching logic byte-identical** to the reviewed worker that passed v0.4: exact and normalized checks for statements and proofs, over the same protected inventory plus the development-panel binding. Deliver a diff against `boundaryRelease13` that changes only the term binding and the request schema.
4. **Tests:**
   - a synthetic positive case, a planted hit for each protected family and for the development panel;
   - a synthetic negative case;
   - the December term rejected;
   - a wrong schema rejected;
   - a missing or mismatched binding rejected;
   - **a regression run** that replays the v0.4 Mathlib candidate through the ported worker under the January term and reproduces v0.4's recorded result of 0 remaining flags.
5. **Delivery:** send the diff, tests and aggregates in one ZIP to Zahedi for a static review. Ask me for upload approval with the exact SHA-256.

**Zahedi:** review the diff statically. Check that it touches only the term binding and the request schema, that the matching code is unchanged, and that the regression test is present. Report the aggregate.

**Director:** once the review passes, I confirm the worker digest in one line. FormalMath then launches the protected Formalpedia comparison once, inside isolation, and records aggregates only.

The comparison is due by 4 January. If the port cannot keep the matching logic unchanged, stop and report why.
