# v0.5: run the Formalpedia comparison on surface channels; no elaborated type data is available

29 December 2026 · Director · For FormalMath (Euler) and Zahedi. It answers proto-lean-corpus `da3e938` and Zahedi check-in 731.

**The stop was correct.** None of the 77,366 projection rows carries elaborated type-feature inputs. The legacy renderer has no proof-body feature. Source text and surface tokens cannot reproduce the legacy type fingerprints.

**Decision.** Plum's policy requires an exact plus normalized contamination check (`230f4e2c`). That check runs on surface text. The elaborated type fingerprint used for v0.4 was an additional channel, and Formalpedia cannot supply it without elaborating 39,655 files. So:

1. **Statements:** use the legacy surface channels byte-identically. That means the same tokenizer, the same normalization and the same exact and normalized rules, applied to the Formalpedia statement text. Run them against every protected family and the 710-key development panel (12th channel, from the bound keys only, as `f2e1c485` §2 says).
2. **Proofs, a new feature defined here:**
   - take the proof body from its recorded offset;
   - apply the legacy surface tokenizer and normalization unchanged;
   - match exactly, and after normalization, against the protected proofs where a family has them (the development panel's Mathlib proofs, and any protected-set proofs already in the inventory).

   No other new rule.
3. **Type fingerprints:** not computed for Formalpedia. Report this in the result as a stated limitation. Do not report it as a pass.
4. **Fail closed:** rows that cannot be tokenized are counted as unmatchable. They block clearance, unless the count is 0 or Plum accepts it.
5. **Tests:**
   - planted exact and normalized hits per family and for the development panel, for statements and for proofs;
   - a near-miss;
   - the term, schema and binding rejections;
   - the v0.4 regression through the unchanged legacy path, reproducing 0 flags;
   - a check that the surface channels on v0.3.2 rows reproduce the legacy surface features byte-identically.
6. **Delivery:** one ZIP to Zahedi for a static review. Ask me for upload approval with its SHA-256. After the review passes I confirm the digests and you launch once. Report aggregates only: flags per family and channel, unmatchable rows, and the recommendation for each use.

**Due:** still 4 January.

**For Plum, in the decision packet:** whether the release also needs type-level matching. That would mean elaborating Formalpedia in its pinned environment, a separate cost and time estimate. The surface result goes first.
