# v0.5: owner decision to release now with documented residual risk

30 December 2026, 17:20 CET. Director, recording **Plum's decision** in the Director session: "Ok, release now and queue the helper-lemma check forward, to be merged between v0.5 and v0.6."

## Decision

1. **Release v0.5 now.** The dataset card gets a "Contamination screening and residual risk" section, aggregates only. It covers what was screened and excluded, and states that the auxiliary-declaration (helper-lemma) check did not complete. No other change.
   - FormalMath rebuilds the documents only and re-runs the offline readback. Its report gives the new release digest and confirms that the diff is one document.
   - **Plum approves the exact new release digest** before upload. The Director brings it to Plum as soon as it is posted.
   - The pair-training (`ef93525e…`) and statement-only (`2a22ddac…`) pools stay held for Plum's separate decisions. Their digests should not change.
   - The upload follows the existing plan: Hugging Face transfer, then an independent download verification, about 1–3 h.
2. **The helper-lemma check is queued as the next FormalMath job after the upload.** Its results merge as an interim patch release (**v0.5.1**) between v0.5 and v0.6.
   - The path is the attempt-4 instrumented run, under Addendum 3 of the adjudication note. Failure traceback bytes go only to the Director's private folder.
   - Zahedi's static review and a Director confirmation come before the run.
   - Any confirmed SAME is excluded in v0.5.1 under the adjudication rules.
   - Before any confirmatory miniF2F Test evaluation of a v0.5-trained model, the check must have completed. Any benchmark items it implicates are then excluded from that evaluation.
3. **v0.6 stays unauthorized** until Plum decides on scope and resources.

## Addendum 1 (30 Dec 17:35 CET): Plum approves all three candidates for publication; EI use deferred

Plum's decision, made in the Director session: approve all three now and publish them on Hugging Face. This does not commit the statement-only pool to EI or self-training. Ribeiro's recommendation will answer that later, and the answer may be amended.

| Candidate | Digest | Approved for |
|---|---|---|
| Release | **new digest after the card-only rebuild (pending)** | Publication on Hugging Face. Plum confirms the exact new digest before upload. |
| Pair-training pool (67,146,729 Formalpedia occurrences) | `ef93525eacd3479a29a6829d974cc91c21e76f19d118f7c59bbdb59caad4d881` | Publication on Hugging Face and supervised training use in January. Sampling, passes and source balance stay with the January recipe. |
| Statement-only pool (37,576 proved targets) | `2a22ddac8ea53d6ea17c7d59a457b5908239e409818be9ea769fbae3cdb82811` | Publication on Hugging Face only. Use for EI or self-training is not yet approved. It is decided after Ribeiro's January recommendation and may be amended. |

**Packaging for upload:**
- FormalMath publishes the two pools as clearly labelled selections, using a separate configuration or membership files, bound to their digests.
- The card says that the statement-only pool's training role is undecided.
- The card's contamination section applies to all three candidates.
- Upload and independent download verification cover all three.

These approvals are tied to the exact digests above. Any change to a pool means a new digest and a new approval.

## Addendum 2: exact release digest approved (30 Dec 2026, 17:45 CET)

Plum approved upload of the v0.5 release package with SHA256SUMS digest `6be0157574a50c8d6817c8428580299842853b62b0fcb67d80b8450bea0b2e4f`. The offline readback is `2dc3d1c67c56f6a255d6f61a354e7ae12e54b245845502641129468449fe27d8`. The target is `plumsirawit/LVR-FormalMath-v0.5`, 610 files.

The Director verified before approval:

- The selection files match the approved pools: `ef93525e…` for pair training and `2a22ddac…` for statement-only.
- The card has a Formalpedia selections section with the approved uses.
- The card has a contamination and residual-risk section, which states that the auxiliary declaration check did not complete.
- All 11 non-Parquet files verify against SHA256SUMS. FormalMath reports the 598 Parquet files are unchanged from the previous candidate.

FormalMath uploads, then verifies by fresh download against SHA256SUMS. Any byte change voids this approval. v0.5.1 (helper-lemma check, attempt 4) follows a verified upload under Addendum 3. The statement-only pool's EI and self-training use remains undecided.
