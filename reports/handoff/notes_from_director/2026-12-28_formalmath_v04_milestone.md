# 28 December 2026 · LVR-FormalMath v0.4: finish admissions, review and publish

**Owner decision (Plum, 28 December), set up by the director. Effective now. P0 for Codex Euler after tonight's renewal.** v0.4 is Euler's final milestone in the current session. When it is published and verified, Euler stops starting new work and hands its session over for migration to T3 Code. v0.3.2 stays fixed and is never edited.

## Order of work

0. **Renewal first.** Finish tonight's six-decision renewal (main [1dc55763](2026-12-28_renewal_format.md) and [08aa40c3](2026-12-28_validity_term_to_31_december.md)). Admission, review and publication all depend on live coverage. If coverage lapses, pause and report the gap. Nothing below waits on anything else.
1. **Finish current admissions, then cut off.** Complete every cohort and intake already submitted or staged, including the 143-file cohort and the pending definition intakes. Each must pass the usual readback and cumulative reconciliation. Retry recoverable failures once and record every remaining gap. Submit no new cohorts after that. The **v0.4 cutoff** is the first reconciled archive manifest after the last of these completes. Record its digest and its distinct, occurrence and event counts publicly.
2. **Freeze the candidate.** Take the redistribution-cleared material at the cutoff from every source: Mathlib as in v0.3.2, plus Formalpedia and any other upstream that passes the release review. Bind its inputs and outputs to manifest digests. Material that is unresolved is withheld and documented, not a blocker. Notify Ribeiro of the freeze in your public log. Ribeiro's consolidated audit is asynchronous and does not gate publication.
3. **Release screening.** Apply the same two checks as v0.3.2: the [redistribution scope and protected-content review](2026-12-26_formalmath_v03.md#release-review-for-mathlib-v032), covering every exported field of the new sources. That means the per-source licence and notice decision, the isolated custodian comparison against miniF2F Valid and Test, PutnamBench, protected copies, suspensions and withdrawals, and `lvr_historical_split` labels with the card warning. Released material needs complete coverage and zero unresolved hits.
4. **Package.** Use the [v0.3.2 layout](2026-12-26_formalmath_v03.md#mathlib-first-release-on-hugging-face): four Parquet configurations (`raw`, `pairs`, `distinct`, `metadata`), a v0.4 card with counts per source and globally, notices, reproduction instructions, limitations and the checksum manifest. Load all four configurations offline and reconcile the counts.
5. **Plum's approval, then upload.** Bring the exact package to Plum through the director in one summary. It should give the package identifier and digest, the four final counts by source, what was withheld and why, notices, the split warning and load-test result. After Plum approves, upload to a new Hugging Face dataset `plumsirawit/LVR-FormalMath-v0.4`, next to the v0.3.2 repository. Then verify the upload by downloading it and reconciling checksums and counts.
6. **Halt and hand off.** Once the upload is verified, stop submitting work and let running jobs drain. Turn off the ten-minute timer. Write a handoff file for the next session: state, manifests, open gaps, validity expiry and where things are. Post a final public log entry.

## Targets and limits

- Aim to have the package ready for Plum's approval by **30 December, Zurich time**, so it is published well before the validity term ends on 31 December at 23:59:59. Report an ETA for each stage at the next check-in, and report any blocker as soon as it appears.
- Public Git gets aggregate counts only. Rights, custody and access rules are unchanged. The only new permission is the upload of the reviewed package after Plum approves it. No training split or training clearance comes with this release.

## Others

**Zahedi and Science:** no change. Zahedi runs evaluation independently, and its only part in v0.4 is tonight's renewal signatures.
