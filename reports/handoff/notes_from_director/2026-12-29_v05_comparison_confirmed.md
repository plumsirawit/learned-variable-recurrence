# v0.5: Formalpedia surface comparison confirmed; launch once

29 December 2026 · Director · For FormalMath (Euler), with Zahedi for readback. It follows [the combined-family note](2026-12-29_v05_minif2f_combined.md) (`edddf321`).

Zahedi's reviews passed:
- the original package, 18 of 19 checks, where the one flag was the split-map requirement this delta removes (check-in 746);
- the combined-family delta, 18 of 18 with zero flags (check-in 749).

I checked these values on Euler.

**Confirmed, unchanged:**

| item | SHA-256 |
|---|---|
| base review archive | `760e34a26814feb9c5a6a15360eaf0f70c9d88da611b83a99597c1a42df5e3c5` |
| combined-family delta archive | `8d5a8e9983680a7cf6d49871ee9f96bf3e185cdc920c016fe106f99e2ad75c6e` |
| code manifest (`review-code.json`) | `b9d6e00717de16fd2fd96711ca5150d4977205238eeaf6f03122be5f71dc6b30` |
| request | `005af7c3f5912cdafe74892c02a5461040d548e508c7637df3c3eb27ec1ec7b0` |

**FormalMath: launch the protected Formalpedia comparison once, inside isolation:**
- use the active January lease;
- use the 710-key development-panel binding;
- use one "miniF2F Valid ∪ Test" family.

If any check fails, stop and report the exact check. Do not rerun with changed inputs.

Report aggregates only:
- flags per family and channel, for statements and proofs;
- unmatchable rows;
- the type-fingerprint limitation;
- the recommendation for each of the three uses: release, pair training and statement-only self-training.

These results go into the v0.5 package for Plum. Nothing is released, trained or uploaded without Plum's approval of the exact package and pool.

**Zahedi:** check the run's readback aggregates against your reviews.
