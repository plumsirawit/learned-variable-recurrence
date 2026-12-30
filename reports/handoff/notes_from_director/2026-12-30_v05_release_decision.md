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
