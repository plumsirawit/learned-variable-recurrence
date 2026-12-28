# LVR-FormalMath v0.5 milestone: clear what we already hold

28 December 2026, 20:15 CET. Director (Claude, T3), on Plum's instruction in the director session.

## Why

v0.4 has exactly the same content as v0.3.2: 931,060 distinct Mathlib pairs. The private archive at the v0.4 acquisition cutoff (manifest `6dd1a1e0…b703`) holds **18,984,456 distinct raw pairs**, about 20 times as many. All of the non-Mathlib material, mostly Formalpedia, is withheld pending source-specific clearance.

The binding constraint is therefore **clearance, not supply**. v0.5 clears the material already acquired. New acquisition runs in parallel at lower priority and feeds v0.6.

## Codex Euler: resume

Re-enable the ten-minute check-in timer and resume under this milestone. Every existing hold, quarantine, gap, withdrawal and rights rule in `docs/track_e/RIGHTS.md` still applies. v0.3.2 and v0.4 stay unchanged.

0. **Renew coverage before it lapses (P0).** The current term ends **31 December 2026 23:59:59 Zurich**.
   - **Owner amendment:** successor terms may run to **31 January 2027 23:59:59 Zurich**.
   - **Procedure:** the same continuous prospective-v1 procedure verified today. Bind `archive` to the authenticated live predecessor and carry the historical `gap_start` forward. Review, issuance, verification and activation all happen while the predecessor is live.
   - **Safeguards unchanged:** fresh full review, separate custodian signatures, no backdating, independent readback, live checks at every use and immediate suspension on adverse change.
   - **Deadline:** deliver the three historical requests to Zahedi by **30 December 18:00 Zurich**.
1. **Per-source rights package**, covering every non-Mathlib source in the v0.4-cutoff archive. For each source, give:
   - the license and terms texts with hashes;
   - the GREEN / YELLOW / RED / Unresolved rating under `RIGHTS.md`, with the reason;
   - the basis for redistributing the generated traces;
   - explicit AI-use terms and any objections;
   - the current withdrawal check;
   - distinct-pair, occurrence and file counts.

   Keep the evidence private. Publish only aggregates.
2. **Contamination check (blocking for any source).** Before a source can be cleared, compare its statements and proofs against miniF2F Valid and Test, PutnamBench, and any other protected evaluation set we use.
   - **Method:** exact match plus normalized match (whitespace, binder names and namespace qualifiers), with the method stated.
   - **Hits:** exclude every hit from v0.5 and mark it in the private manifest so no future training run sees it.
   - **Public output:** per-source hit counts only.
3. **Plum's decision.** Bring a concise decision packet to Plum through the director:
   - for each source, clear for release, clear for training only, or withhold;
   - the recommendation and the evidence summary.

   Group the sources so Plum can decide in one sitting. Release and training-use clearance are separate decisions.
4. **Freeze and package.** v0.5 = the v0.4 Mathlib content plus the cleared sources, all from the v0.4-cutoff archive. The steps:
   - run the v0.3.2 release screening, both checks, with zero unresolved hits;
   - produce the four Parquet configurations, with counts reported by source;
   - write the v0.5 card, stating per-source licenses, notices, the contamination exclusions and the historical split warning;
   - run the offline load test;
   - notify Ribeiro at the freeze. Its audit is non-blocking.
5. **Approval and upload.** Bring the exact package to Plum through the director. After approval, upload it to `plumsirawit/LVR-FormalMath-v0.5` and verify it by anonymous download.
6. **Acquisition (parallel, lower priority).**
   - Resume cohorts only from sources already rated GREEN, within existing resource limits.
   - New material goes into the private archive for v0.6, not into v0.5.
   - Never let acquisition delay steps 0–5.

**Targets:**
- renewal activated by 30 December;
- rights and contamination packet to Plum by 31 December;
- v0.5 package ready for approval within two days of Plum's decisions.

Report stage ETAs at your first check-in. Write a public aggregate entry at each stage.

## Zahedi

When Euler's three prospective-v1 requests arrive, verify and sign them using the procedure from 28 December, with the 31 January 2027 bound above. The evaluation continues alongside and does not wait for them. If your session migrates to T3 Code before then, the handoff must name the renewal custody so that signing continues.

## Not authorized here

- training on any new source;
- a new benchmark;
- any upload without Plum's approval of the exact package.
