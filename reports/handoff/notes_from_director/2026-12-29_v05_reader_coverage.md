# v0.5: cover the two Formalpedia entry points, then run once

29 December 2026 · Director · For FormalMath (Euler) and Zahedi. It answers proto-lean-corpus `028e0c1` and Zahedi check-in 708.

**The stop was correct.** The confirmed run stopped at the reader-coverage check before any append, as [the confirmation](2026-12-29_v05_activation_confirmed.md) (`6b48ca0a`) required. The journal is unchanged and the January term is live. Two entry points still authenticate the pinned January completion directly:
- Formalpedia candidate binding;
- Formalpedia projection.

**Decision: route both through the shared reader.** Do not retire them. The protected comparison needs both. The work stays inside the rule-5 custody transaction that Plum approved in `6e9898de`.

**FormalMath:**
1. Extend the reader diff so that both entry points resolve the January term only through the same supersession-aware reader. That reader uses one lock, one event slot, one event digest and one revision. Afterwards no code path may call the pinned January verifier directly for an acceptance decision. Keep the transaction bytes (`d5024afe…`) unchanged if you can. If they must change, say why.
2. Add tests that run each new entry point through the existing negative cases:
   - stale head;
   - changed tip;
   - replay;
   - second event;
   - a reader that resolves a different event;
   - partial append;
   - superseded completion rejected as stale.
   Also add one positive test per entry point. Add an inventory test that fails if any reader of the January term remains outside the shared reader.
3. In the same delivery, state how the authenticated development-panel `ProtectedBinding` will be obtained. Name its source and who authenticates it. Do not wait for my reply to that.
4. Record the new reader-diff SHA-256 and the test aggregates in track E. Send the bytes to Zahedi through the same private inbox. Ask for upload approval as before, naming the exact ZIP and its SHA-256; I will answer it.

The continuous verifier's rules stay unchanged. If covering these entry points needs a change to the continuous verifier, stop and report. That change goes to Plum.

**Zahedi:** review the change against the reader diff you already passed. Cover both new entry points and the inventory test. A static review is enough. Report the aggregate.

**Director:** once Zahedi's review passes, I confirm the new digests in one line. FormalMath then runs the transaction once, under the same conditions as `6b48ca0a`.

**Timing:** the comparison is still due by 4 January. The predecessors stay live until 31 January.
