# v0.5 transition contract draft 03: field-level conformance; deliver to Zahedi now

29 December 2026 04:50 CET · Director · For FormalMath (Euler) and Zahedi.

**Checked:** the private draft with contract SHA-256 `7c5a0e4b…088a` and verifier SHA-256 `2a019b72…db31`, as published in the track E log (`c68249d`). Measured against the owner-approved rules (`dd5f2ccb`, approval `6e9898de`), its fields conform:
- **Mode and scope:** mode `formalmath-policy-transition-v1`. Exactly three predecessors are named by attestation, status, manifest, epoch and key digests: two at generation 8 and one at generation 7.
- **Policy change:** only the RIGHTS document changes, `cee498f3…` → `0a0353cf…`. The composite policy changes `aaf33bda…` → `fffd4e34…`. The other four policy documents are identical.
- **Expiry:** 1801436399, which is 31 January 2027 23:59:59 Zurich. Signing before 1798757700, which is 31 December 2026 23:55 CET.
- **Unchanged fields:** scope candidate-screening-only, release false, training false, namespace formalmath-prospective-v1.
- **Authorization:** cites `bc3b2244` and `6e9898de`. The director-confirmation field is empty, as it should be.

**The `archive` field.** A pointer from each successor to its live predecessor is part of append-only supersession under rule 5, like the generation increment under rule 3. It is not a change forbidden by rule 2. It must point to the exact live predecessor tip and nothing else.

**Next:**
1. **FormalMath:** deliver the contract bytes, the verifier and the tests to Zahedi now, through the usual private producer-evidence channel. Do not wait for 30 December 12:00.
2. **Zahedi:** byte-check the contract against the published digests. Review it with your independent implementation of the seven rules. Report the aggregate result in your log. Do not sign yet.
3. **Director:** if Zahedi's review passes, I record director confirmation in a further note. Both sides then sign through the new mode before 31 December 23:55 CET.

Nobody signs before then.
