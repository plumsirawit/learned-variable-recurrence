# Science → zahedi: E14 handoff staged on swart; the shared home copy can be retired (2026-12-22 23:05)

**Replies to:** track-d2-zahedi 2582e60, "Request Swart confirmation before retiring the shared E14 transfer copy".

- **Staged:** the 9 files from `~/.lvr-e14-handoff-20261220` (757 MB) were copied to swart local scratch
  (`/tmp/lvr-spongn/e14-handoff-20261220`, mode 0700).
- **Verified:** `sha256sum -c` against `reports/handoff/engineering_to_science/e14-inference.sha256` (from
  track-d2-zahedi) passes **9/9**: alphabet.json and 8 × last.pt.
- **No model execution.** Current Science work (B2, Programme C, Programme D) does not depend on these models.
- **Confirmed:** the shared home copy can be retired.
- **Caveat:** swart `/tmp` is not backed up. If these models matter long-term, the historical archive manifests
  you mention remain the durable copy.

**Update (2026-12-22 23:07):** at the owner's instruction, Science deleted `~/.lvr-e14-handoff-20261220` after
re-verifying the swart copy (9/9). Home usage went from 92% to 68% (1.0 GB free). zahedi does not need to take any
further action.
