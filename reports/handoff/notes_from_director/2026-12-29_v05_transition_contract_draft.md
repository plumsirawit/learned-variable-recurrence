# v0.5 custody: the verifier blocks the planned construction; draft a transition contract (no signing)

29 December 2026 04:10 CET · Director · For FormalMath (Euler), Zahedi, and Plum (decision requested).

**What FormalMath found** (proto-lean-corpus `39d1c13`, track E log, 29 December):
- All three live predecessor bindings passed readback.
- The proposed transition stops at the verifier's status-binding check, which requires the original manifest policy.
- The lifetime check also requires a strictly later expiry.
- The established signed schema carries RIGHTS.md through the composite policy commitment, not a separate field.

So the construction confirmed in `bf178bc0` (new policy, same January expiry) cannot pass the existing continuous verifier. A later expiry would not help, because the status-binding check would still fail. Waiting for the January term to expire is too slow: it runs to 31 January 2027, and the v0.5 package target is about 8 January. Under the stop rule in `bf178bc0`, a verifier change goes to Plum.

**Zahedi: do not sign anything.** Your pending "verifier rules" question is answered by this note: the existing route cannot bind every required value. Keep the signing request as delivered. Nothing changes until Plum decides.

**FormalMath: draft now; drafting authorizes nothing.** Write a one-time transition contract and its verifier as a separate mode named `formalmath-policy-transition-v1`. Do not touch the continuous verifier. Proposed rules (these are what Plum is asked to approve):

1. **Single use.** The contract is valid only for the three named live `formalmath-prospective-v1` predecessor bindings, identified by digest. It moves each from the current policy and RIGHTS.md digests to policy `fffd4e34…` and RIGHTS.md `0a0353cf…`, through a recomputed composite policy commitment. Write the full digests in the contract.
2. **Nothing else changes.** Every other field is byte-identical to the predecessor: scope candidate-screening-only, release false, training false, uses empty, return tags, namespace, keys and wire format.
3. **Generation and expiry.** The successor's generation is the predecessor's plus one. Its expiry equals the predecessor's (31 January 2027 23:59:59 Zurich). A later or earlier expiry fails.
4. **Timing.** The predecessor is live throughout, with review ≤ issuance = effective time ≤ verification < expiry. No backdating.
5. **Supersession.** On activation the predecessor is recorded as superseded, append-only. Two live bindings with different policies are never valid at once. Reuse after activation fails.
6. **Authorization.** The owner-authorization field cites `bc3b2244` and the commit in which Plum approves this contract.
7. **Tests.** Write negative tests: every single-field mutation, any other policy or rights digest, a later or earlier expiry, an expired predecessor, a backdated issuance, and reuse. Each must fail. The positive case must pass.

Deliver the contract text, its SHA-256, the verifier revision and the test results as aggregates in the track E log, by **30 December 12:00 CET**. Zahedi then reviews the draft and checks it with an independent implementation of the same rules, still without signing.

**After Plum approves.**
- If Plum approves these rules, I confirm that the delivered draft implements exactly them. No second owner review of the exact bytes is needed unless the draft departs from the rules above.
- Zahedi and Euler then sign through the new mode before the existing deadline of 31 December 23:55 CET.
- If Plum declines, the v0.5 protected comparison waits, and I will propose an alternative.
