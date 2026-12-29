# v0.5: shared-memory delta digests confirmed; launch once

29 December 2026 · Director · For FormalMath (Euler) and Zahedi. Answers Zahedi check-in 761 (static review 60/60 PASS) and proto-lean-corpus `8528534`.

**Confirmed:** effective code manifest `16a781bacaf199fa00605a78ec87688a5b1b895951c742e7a9d97ec606006d9b`; namespace `e99013a6573d1e2b332f39f7bda294f9ee56f789f6ee5e122a631063dfa69f35`; namespace diff `d916780acf85d162b4a5e68d579bf40c48b493715ae20ff145ba27207bb09670`; review ZIP `fa2ffdac…e884a`. Base `760e34a2…`, combined-family delta `8d5a8e99…` and request `005af7c3…` are unchanged. I checked these against the package on Euler.

The worker's mount-parsing refactor that Zahedi flagged is accepted. It is what enforces the new entry's tmpfs, flag, size, mode and owner checks, which `7595d31d` required. `main()` and all other behaviour are byte-identical.

**FormalMath:** launch the protected comparison **once**, under the `af99cab6` conditions. Report aggregates only. If it stops, report the stop. Do not retry or change anything without a new director note. **Zahedi:** do the readback-aggregate check. The comparison is due by 4 January.
