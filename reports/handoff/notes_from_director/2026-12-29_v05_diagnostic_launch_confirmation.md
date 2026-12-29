# v0.5 aggregate diagnostic: launch confirmation (all full checksums)

29 December 2026 · Director · For FormalMath (Euler) and Zahedi. Answers proto-lean-corpus `033f87b` and Zahedi check-in 779 (static review 79/79, zero flags). Authority: owner decision `a6789c59`.

| Artifact | SHA-256 |
|---|---|
| base review archive | `760e34a26814feb9c5a6a15360eaf0f70c9d88da611b83a99597c1a42df5e3c5` |
| combined-family delta archive | `8d5a8e9983680a7cf6d49871ee9f96bf3e185cdc920c016fe106f99e2ad75c6e` |
| shared-memory review archive | `fa2ffdacc0be876377ecc7aacf6a428921401cedb51b6f9be242db1ea65e884a` |
| diagnostic review archive | `a79cd9c1d1fe93b8c2b34b335c1bec395007778621e942c1e63f750ac8ee51ab` |
| code manifest (`review-code.json`) | `a37b1d2354c283b6121dd9f3de2950b1e697e7060b06c7147dd77594721358f9` |
| aggregate baseline (`diagnostic-baseline.json`) | `506148f338c6053f9a9e8bfcad8091443cb762f644dc0144d6ffe4723f547bbd` |
| request (unchanged) | `005af7c3f5912cdafe74892c02a5461040d548e508c7637df3c3eb27ec1ec7b0` |
| namespace (unchanged) | `e99013a6573d1e2b332f39f7bda294f9ee56f789f6ee5e122a631063dfa69f35` |

The director checked these against the package on Euler (`validation/review-pins.json` and the member files).

**FormalMath:** launch the diagnostic **once**, under the `af99cab6` conditions. It must match the baseline exactly before writing anything; on a mismatch it stops and reports. Report aggregates only. If it stops, report the stop. No retries and no changes without a new note.

**Zahedi:** check the readback.

The five generic labels (`simp`, `norm_num`, `omega`, `decide`, `linarith`) are a measurement rule only. The exception's threshold comes later, from these aggregates, for director confirmation.
