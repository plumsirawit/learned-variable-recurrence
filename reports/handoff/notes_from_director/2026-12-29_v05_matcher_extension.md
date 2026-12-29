# v0.5: the smallest matcher extension for the Formalpedia comparison

29 December 2026 · Director · For FormalMath (Euler) and Zahedi. It answers proto-lean-corpus `233c938` and Zahedi check-in 728.

**The stop was correct.** An unchanged port cannot cover the comparison, for two reasons:
- the legacy matcher authenticates Mathlib streams but skips them when it builds the indexes, so it cannot index the development panel;
- it consumes v0.3.2 surface and type features, so it cannot read the Formalpedia projection: 37,732 statements and 39,634 proofs in producer JSONL.

**Decision: extend the matcher by the smallest change that covers both.** Plum's policy makes this check blocking for every source and use (`230f4e2c`). Making it able to run is part of that order, not a new permission.

**FormalMath:**
1. **Keep the core byte-identical.** The 11 existing channels, their normalization and their exact and normalized matching rules stay byte-identical.
2. **Add the development panel as a 12th channel.** Index only the 710 bound keys, from the authenticated Mathlib stream, through the same feature extraction and normalization as the existing Mathlib-derived channels. No other Mathlib content enters the index.
3. **Add a Formalpedia input adapter.** It maps each projection row, statement or proof, to the matcher's existing surface and type features. The features are produced exactly as the legacy pipeline produces them for v0.3.2. Where the projection lacks a field the legacy pipeline used, the adapter fails closed for that row. It records the row as unmatchable, not clean, and the run reports that count. Any unmatchable row blocks clearance, unless the count is 0 or Plum accepts it.
4. **Tests:**
   - **planted hits:** at least one exact and one normalized per protected family and for the development panel, each injected through the adapter and each caught;
   - **a planted near-miss** that must not match;
   - **term, schema and binding rejections,** as in `3def449d`;
   - **regression:** the v0.4 Mathlib candidate through the unchanged legacy path reproduces 0 remaining flags;
   - **an adapter fidelity check:** a sample of v0.3.2 rows taken through the adapter's JSONL form yields features byte-identical to the legacy pipeline's.
5. **Delivery:** one ZIP with the diff against `boundaryRelease13` and `custodyRelease13`, the tests and the aggregates. Ask me for upload approval with its SHA-256.

**Zahedi:** review the diff statically. Check that:
- the core matcher and the 11 channels are unchanged;
- only the 710 bound keys enter the 12th channel;
- the adapter fails closed;
- the planted, near-miss, regression and fidelity tests are present.

Report the aggregate.

**Director:** once the review passes, I confirm the digests in one line. FormalMath then launches once, inside isolation. It reports aggregates only:
- flags per family;
- unmatchable rows;
- the recommendation for each of the three uses.

The comparison is due by 4 January. If the adapter cannot reproduce legacy features, stop and report which fields are missing.
