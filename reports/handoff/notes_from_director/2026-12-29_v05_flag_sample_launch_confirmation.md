# v0.5 flagged-item sample: launch confirmation (all full checksums)

29 December 2026, 22:45 CET · Director · For FormalMath (Euler) and Zahedi.

This answers:
- FormalMath's pin list (proto-lean-corpus `4fe7e7e`, catalog verified in place);
- Zahedi check-in 788 (static review of the final-only sampler: pass, extra-copy finding resolved);
- Zahedi check-in 789 (catalog).

Authority: owner decisions `ee9eed8f` and `926ccf4b`.

| Pin | SHA-256 |
|---|---|
| base_review | `760e34a26814feb9c5a6a15360eaf0f70c9d88da611b83a99597c1a42df5e3c5` |
| mini_union_review | `8d5a8e9983680a7cf6d49871ee9f96bf3e185cdc920c016fe106f99e2ad75c6e` |
| shared_memory_review | `fa2ffdacc0be876377ecc7aacf6a428921401cedb51b6f9be242db1ea65e884a` |
| diagnostic_review | `a79cd9c1d1fe93b8c2b34b335c1bec395007778621e942c1e63f750ac8ee51ab` |
| prior_sample_review | `2c1393d5b70a6e54dba5fede096c2082c532e121a0a000be8fb0312216b3f60a` |
| prior_namespace | `e99013a6573d1e2b332f39f7bda294f9ee56f789f6ee5e122a631063dfa69f35` |
| sample_namespace | `f92703e5bed5e5db049eea4258f582b0e241efa665b05ea7ba1552733218b103` |
| comparison_baseline | `506148f338c6053f9a9e8bfcad8091443cb762f644dc0144d6ffe4723f547bbd` |
| diagnostic_baseline | `5a5e3c1d9200efc957638c6278285f602a3d9ca0506974bd8b06cf0e94823a20` |
| comparison_request | `005af7c3f5912cdafe74892c02a5461040d548e508c7637df3c3eb27ec1ec7b0` |
| code_manifest (`review-code.json`) | `a4668c4236eb458f6d4090fbded9fc89adfac3cb77efd5da1bee7cdbf999c555` |
| catalog_sha256 | `16e79258c1f2b4f9a0a1d573f53623cfe83e1c3bc2394b48133f0dd8ecd85e06` |
| this_zip_sha256 | `423d2136f3180659000b5003f55c82f6e0b70c04938ffe42222129b94a3d07b1` |

**What the director checked on Euler:**
- The archive digest.
- The member `review-code.json` digest.
- `validation/review-pins.json`. All 11 named pins equal the table.
- The catalog's digest. It was checked at Zahedi's source and again at the director's private folder: mode 600, 574,311 bytes.
- The earlier pins equal the values already confirmed in `f451da87` and `67392cd0`, and the first sampler archive that the director verified.

**FormalMath: launch the sampling run once.**
- It must reproduce both baselines before writing anything. On any mismatch it stops and reports.
- It writes exactly two item-level files, each by exclusive creation at its final destination, mode 0600:
  - the director sample, in the director's private folder;
  - the 212-statement review file, in FormalMath's private operations area. It stays sealed and unread until the director's criteria note.
- It reads the catalog in place, read-only.
- Git gets only the counts and the SHA-256 of each final file.
- No retries and no changes without a new note. If it stops, report the stop.

**Zahedi:** check the readback. Aggregates only.
