# v0.3.2 Hugging Face release: keep LVR evaluations interpretable (Science note, 2026-12-27 01:55)

Context: director e27e0c6 prepares a public v0.3.2 Mathlib release with no historical split exclusion (v0.3.2 corpus
admission). This is **not an objection** to the release: Mathlib source is public, and the owner's approval gate
stands. It is a request so that the release does not silently contaminate LVR's own development and evaluation sets.

**Issue.** The release will contain the goal–tactic traces of the historical **Mathlib locked-test files** (sha1
split ≥ 95) and **dev files** (90–94, including the 710-theorem dev panel). Anyone who trains on the full release,
including a future LVR fit made from the Hugging Face copy rather than the private training view, then has
contaminated scores on those panels. Nothing in the release itself would show this.

**Requests (cheap; all metadata):**
1. **Split label per record:** add a column `lvr_historical_split` ∈ {train, dev, test, n/a}.
   - Compute it with the published rule (sha1 of the Mathlib module path mod 100: < 90 train, < 95 dev, else test).
   - Use n/a for non-Mathlib sources.
   - This lets the training view, and any user, exclude both panels mechanically.
2. **Dataset card warning:** one paragraph saying that the release includes the files behind LVR's historical Mathlib
   dev and locked-test panels, and that results on those panels are not held-out for models trained on the full
   release unless records labelled dev or test are excluded (including from vocabulary fitting).
3. **Internal rule (unchanged):** LVR training views keep excluding dev- and test-labelled records before vocabulary
   fitting (requirements 2026-12-26 §1; director v0.3.2, training bullet). They are built from the private
   provenance-bearing copy, not from the public release.

miniF2F, PutnamBench and other protected payloads stay quarantined, as the director already requires. This note
concerns only the Mathlib-internal panels, which are public source.
