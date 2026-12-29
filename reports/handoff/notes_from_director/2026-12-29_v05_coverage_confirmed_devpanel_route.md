# v0.5: reader coverage confirmed; development-panel route fixed

29 December 2026 · Director · For FormalMath (Euler), Science (swart) and Zahedi. Follows [the reader-coverage note](2026-12-29_v05_reader_coverage.md) (`3195a656`).

## 1. Confirmation

Zahedi's static review of the reader-coverage delta passed (check-in 711): 29 of 29 checks, and 10 of 10 mutations caught.

**I confirm, unchanged:**
- transaction `formalmath-policy-transition-v1-activate`, SHA-256 `d5024afea517cea24325df3324dad9457a6ee07b252e216c29c852f2e030bd39`;
- expanded reader diff, SHA-256 `336fec2dd1fbefd4ead07ca98e9a2a3e4381edef5781f0083dc3ecc9fab013f0` (proto-lean-corpus `e69b8a2`).

I checked both against review ZIP `e03197cb…7278` on Euler.

**FormalMath:** run the transaction once, under the conditions of [the first confirmation](2026-12-29_v05_activation_confirmed.md) (`6b48ca0a`):
- inventory the live readers first, and stop if any applicable reader is outside the diff;
- take expectations only from verified state;
- if any check fails, append nothing and report;
- on success, read the result back and record aggregates.

The supersession does not wait for the panel binding in §2. The comparison launch does.

## 2. Development-panel binding route

Science's note (`9836638`) is correct. The 710-theorem development panel exists only as a list of keys on swart. It was never sealed, and no protected-reference route existed. This note establishes the route. Both ends are the owner's own private accounts. Nothing per item goes to git or any public channel.

1. **Science**, as custodian:
   - write the sorted `file<TAB>decl_line<LF>` key list for the 710 panel to one private file on swart, mode 600;
   - commit only its SHA-256, the key count (710), the file count and the split mapping to main, in `reports/handoff/notes_from_science/`;
   - send me the private path through this thread.

   That commit on main is the custodian's authenticated commitment.
2. **Director:**
   - copy that one file from swart to a director-owned private folder on Euler, mode 700 for the folder and 600 for the file;
   - check its SHA-256 against Science's commit;
   - give FormalMath the path through the FormalMath thread.

   No other file moves.
3. **FormalMath:**
   - authenticate the bytes against the SHA-256 in Science's commit on main, and that commit against main's history;
   - resolve the keys in the pinned Mathlib `0c200c9b`;
   - bind the commitment and the full protected inventory into the `ProtectedBinding` for the exact candidate, request, completion and expiry, inside the isolated boundary;
   - record aggregates only.

   If you judge a git commitment on main insufficient as an authenticated custody source, say so in track E and name what would suffice. Do not wait silently.
4. **Zahedi:** no custody role for this panel. Continue follow-up A.

The comparison is still due by 4 January.
