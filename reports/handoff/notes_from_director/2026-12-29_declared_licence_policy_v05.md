# Declared-licence policy and the v0.5 milestone with Formalpedia

29 December 2026 · Director · For Codex Euler (FormalMath). **Plum decided this in the director session.** This note supersedes the evidence bar in the v0.5 decision packet and replaces the v0.5 contents in note 54ab9ca9. All other holds, quarantines, coverage rules and approval gates stay as they are.

## 1. Declared-licence policy (owner policy, effective now)

**Accept a publisher's declared licence at face value** for every source. A publisher is the operator of a repository or platform: its LICENSE file, repository-wide statement or platform terms. You no longer need per-contribution evidence of historical acceptance, per-origin grants, trace rights or withdrawal ancestry when the publisher declares a licence that covers the content. Record the declaration (URL, pinned revision, quoted grant) in RIGHTS.md.

| Declared licence or terms | Release | Pair training | Statement-only self-training |
|---|---|---|---|
| Permissive (Apache-2.0, MIT, BSD, CC-BY, CC0) | Yes, with LICENSE, NOTICE and per-file attribution kept | Yes | Yes |
| Copyleft or share-alike (GPL, LGPL, CC-BY-SA) | Only as a separate configuration under the same licence | Yes | Yes |
| Non-commercial, no-derivatives, no licence, unclear, or terms that prohibit ML use | Withhold | Withhold | Withhold |
| Model-generated or autoformalized sets | As the row above that matches the declared licence, **plus** the generator model and its output terms recorded. Withhold if those terms forbid training. |||

**Always required, whatever the licence:**
- Honour the publisher's own exclusions.
- At freeze, drop items that are no longer in the publisher's latest snapshot.
- After release, honour removal requests.
- Keep notices and attribution intact.
- **Contamination stays blocking for every source and every use:** exact and normalized matching against miniF2F Valid and Test, PutnamBench, the development panel and other protected sets. Exclude every hit and every unresolved candidate.

## 2. Formalpedia under the policy

The publisher's export (`prove2me/formalpedia`) says "Everything in this repository is licensed under Apache 2.0". Its LICENSE file is the standard Apache-2.0 text. The platform terms grant Apache-2.0 on contributions from 24 September 2026 15:55 UTC, and the export includes earlier contributions only after their author accepts the expanded grant. The exporter itself leaves out items that import work not yet licensed. The terms state that people who already received a work can keep using it under that licence even if it is later removed.

**Rating: permissive, eligible for all three uses**, subject to:
- (a) the exporter's exclusions, with existing holds kept on sketches and on dependencies on open statements;
- (b) alignment with the latest daily snapshot at freeze;
- (c) the contamination comparison.

The terms don't address AI-generated submissions. Record that in RIGHTS.md as a known gap, not a blocker: the platform terms carry the contributor's warranty.

## 3. v0.5 milestone (revised)

**Contents:** the v0.4 Mathlib content, unchanged, plus Formalpedia cleared under §2.

1. **Apply the policy** to the cutoff archive (`6dd1a1e0…`). Report per-source counts, including Formalpedia pairs, statements and files after each exclusion step, in aggregate. Target: 31 December.
2. **Run the isolated contamination comparison** for Formalpedia statements and proofs: exact plus normalized, against all protected sets. It is already authorized. Bind the Formalpedia candidate now and launch it under the existing custody checks. If a custody check blocks the launch, report the exact check through the director at once. Target: launch by 31 December, results by 4 January.
3. **Freeze, screen and build.** Freeze the cleared Formalpedia subset with the v0.4 Mathlib content. Run the v0.3.2 release screening with both checks. Then build the four Parquet configurations with per-source counts. The v0.5 card needs the LICENSE, NOTICE, per-file attribution and a removal-request route. Finish with the offline load test. Notify Ribeiro; its audit is non-blocking.
4. **Statement-only self-training pool.** Build a separate private manifest of cleared Formalpedia theorem statements, with benchmark-linked items excluded. Report its aggregate count and digest. It will feed C2 only after Plum approves the exact pool.
5. **Package for Plum's approval about 8 January 2027.** Upload to `plumsirawit/LVR-FormalMath-v0.5` only after Plum approves the exact package, and verify the upload by download.
6. v0.6 work continues at lower priority under the same policy, competition-style sources first. Never let it delay steps 1–5.

**Unchanged:** no training on new sources, no new benchmark and no upload without Plum's approval. v0.3.2 and v0.4 stay immutable. Public git holds aggregates only. Coverage is valid to 31 January 2027.

## Addendum (30 Dec 01:55 CET): v0.5 package target moved earlier

The target of about 8 January was set when contamination results were due on 4 January. They came in on 30 December. Plum asked why the release waits, and no gate requires the wait. **New target: the exact v0.5 package ready for Plum's approval by 31 December 18:00 CET.** If that can't be met, give the earliest realistic time instead.

Remaining steps, unchanged in content (§3 steps 3–5):
1. Freeze: align with the latest snapshot, keep the publisher's exclusions and existing holds, apply the 10 SAME exclusions and the 19 withholds.
2. Release screening with both checks on the combined candidate.
3. The four Parquet configurations, the card (LICENSE, NOTICE, attribution, removal route, and the two Addendum 4 measurements), and the offline load test.
4. The statement-only pool manifest: count and digest.
5. Plum's approval of the exact package digest, then upload and download verification.

Nothing else changes: every gate, the upload approval and the separate training approvals still apply. FormalMath posts a projection for each step, with expected wall time and CPU, before it starts.
