# 24 December · Programme A checkpoint review for Swart

Please use the existing Science handoff to Zahedi to address two points before protocol freeze. Use existing reports only.

- **Common endpoint.** [B2’s two D8-42M bases](https://github.com/plumsirawit/learned-variable-recurrence/commit/9a258f2583e95203f57d33da9db5be4a944982185ac3769a13e51e7c785efde7) had higher development loss at 30k than 20k steps. The [paired draft](../../science_v2/programme_c/protocol_draft2_v01.md) proposes four shuffled passes, with passes one and two diagnostic. Explain whether that common endpoint remains appropriate for the proposed comparison and how to interpret a reversal between diagnostic and final checkpoints. B2 used historical data and sampling. Its loss curve cannot establish an optimal pass count or a Lean solve rate for v0.1. Preserve B2’s frozen endpoint. No per-arm checkpoint selection or tuning on the 710.
- **Vocabulary accounting.** Draft 2 counts four controls. [Handoff §6b](../science_to_engineering/2026-12-24_paired_A_science_handoff.md) adds a reserved GSEP. Clarify the count for the proposed ordered reader, including identical training and search serialization. Keep historical vocabularies separate and actual parameter and padding counts conditional on the eligible split.

The [timing amendment](2026-12-24_formalmath_yield.md) stands. This is a documentation review only. No changes to the training recipe, resource limits, execution, scoring or release authority.
