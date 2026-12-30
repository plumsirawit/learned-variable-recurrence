# v0.5 flagged statements: review criteria (owner decision)

29 December 2026, 23:40 CET · Director · For FormalMath (Euler). Copy: Zahedi. Follows `ee9eed8f`, `926ccf4b` and the sampling run `3de856bb` (FormalMath `471d9d1`).

## What the director found in the sample

The director read the whole seeded sample: 20 flagged statements each from miniF2F, PutnamBench and the development panel, and 40 proof-only flags.

- **Statements: 59 of 60 are false positives.** None of the 40 miniF2F or PutnamBench flags is the same problem.
  - Almost every flag is a single short line of a long corpus file (1–5 five-token windows), contained in the benchmark statement: a binder such as `(n : ℕ) :`, `(x : ℝ) :`, `∀ k : ℕ,` or `{G : SimpleGraph V}`, or one shared hypothesis line.
  - With so few windows, containment of the smaller set is trivially 100%.
  - Even the closest calls (Lean Workbook problems that share a hypothesis line with a miniF2F problem) have different conclusions.
- **Proofs: 40 of 40 are artifacts.** 34 are one line such as `| succ n ih =>` in files of 140k–1M characters, covering about 0.001–0.01% of the file.
- The matcher worked as designed. The **line-level, candidate-in-reference containment rule** is what produces these flags.

## Decision (Plum, director session)

1. **Exclude nothing on the current flags.** The earlier proposal to exclude all flagged statements is withdrawn.
2. **FormalMath reviews all 212 flagged statements one by one** under the criteria below, from the sealed review file (`d2aa13b9…66ed`).
3. **Proof-only flags are dropped as a class.** A flagged proof is excluded only if its statement is labelled SAME below.
4. **The matcher rule is revised for future audits** (see the last section). That revision is not a gate for the v0.5 package.

## Criteria for each flagged statement

Compare the corpus statement with the matched benchmark statement (and the full benchmark statement from the catalog, where the match is partial). Assign exactly one label:

| Label | Meaning | Action |
|---|---|---|
| **SAME** | The benchmark problem itself is in the corpus item: the same hypotheses **and** the same conclusion, up to renaming, notation, argument order, coercions or trivially equivalent rewording. This includes a corpus item that restates the benchmark theorem verbatim, for example a development-panel Mathlib theorem copied with its statement. | Exclude the statement and every proof linked to it. |
| **NEAR** | Clearly derived from the benchmark problem but not identical: changed constants or answers, a strengthened or weakened variant, or one conjunct of it. | Hold. List it for the director with a one-line reason. No training use until the director decides. |
| **GENERAL** | A general or standard result of which the benchmark is an application or instance, for example Cauchy–Schwarz, AM–GM or a Mathlib library lemma. Solving the benchmark would still need real work beyond quoting it. | Keep. This is normal mathematics (Plum's "Cauchy–Schwarz in both" case). |
| **UNRELATED** | The overlap is only a declaration, binder, hypothesis line, notation or proof idiom. The problems differ. | Keep. |

**Rules:**
- Judge the **mathematical content of the conclusion**, not shared surface text. A shared hypothesis line alone never makes an item SAME or NEAR.
- When unsure between SAME and NEAR, label NEAR. When unsure between NEAR and GENERAL, label NEAR. The director decides every NEAR.
- Development-panel flags follow the same rules. A corpus file that restates and proves a panel theorem is SAME (panel integrity), even though it is not an outside benchmark.
- Read every item. Don't decide by metric thresholds alone.

## Custody and reporting

- **Private record:** write the per-item labels (candidate ordinal, family, label and a short reason) to one mode-600 file in FormalMath's private operations area. Copy SAME and NEAR items, with both texts, to one mode-600 file in the director's private folder on Euler.
- **Public git:** counts per family × label, and the digests of the two files. Nothing item-level.
- **Timing:** finish by 31 Dec 18:00 CET, so the v0.5 decision packet can include the result. If that is not feasible, say so with an ETA.
- Pools stay held until the director confirms the outcome.

## Matcher revision for future audits (recommendation; FormalMath proposes)

Propose a revised rule with frozen thresholds, chosen without looking at labels beyond this sample:
- **Minimum shared windows:** containment counts only if at least *k* shared five-token windows (suggested *k* ≥ 8) cover at least half of the benchmark statement's windows, including its conclusion.
- **Main direction:** benchmark in corpus. Candidate-in-reference line matches with fewer than *k* windows no longer flag.
- **Proofs:** proof flags require *k* shared windows **and** a minimum share of the proof body.

Report how the revised rule would have treated the 212 reviewed items, as a check of its precision and recall. Apply the revision at the next corpus audit, after director confirmation.

## Addendum, 29 December 23:45 CET: review outcome and two targeted checks

FormalMath's labels (proto-lean-corpus `7917e65`) cover the 212 distinct statements. Per-family counts can overlap, because one statement can match references in more than one family.

| Family | SAME | NEAR | GENERAL | UNRELATED |
|---|---:|---:|---:|---:|
| miniF2F Valid ∪ Test | 1 | 0 | 1 | 53 |
| PutnamBench | 0 | 1 | 0 | 142 |
| Development panel | 2 | 0 | 0 | 90 |

The director read every SAME and NEAR item in the private file (`d36e828d…7573`).
- **SAME (3), confirmed.** The three items are a Lean Workbook copy of one miniF2F Valid problem and two FamousTheorems restatements of development-panel Mathlib theorems. These statements and their linked proofs are excluded.
- **NEAR (1), ruled keep.** This is a circle-arc construction related to a PutnamBench polygon problem. It is a different construction and does not reveal the answer. It is recorded as GENERAL.

**Targeted checks.** The 5-token matcher does not catch renamed copies, so FormalMath runs two checks before the pools move:
- **(a)** Lean Workbook statements against all 488 miniF2F statements, after α-renaming and whitespace normalization.
- **(b)** FamousTheorems' declared Mathlib names against the 710 development-panel declarations.

Every hit is read and labelled under the criteria above. Git gets aggregates only. The target is still 31 Dec 18:00 CET, and the pools stay held until then.

## Addendum 2 (30 Dec 00:50 CET): targeted checks accepted; build the decision packet

FormalMath's two targeted checks are complete (proto-lean-corpus `4f78a78`):
- **Lean Workbook vs miniF2F, after α-renaming:** 1 exact match. It was already excluded.
- **FamousTheorems vs the dev panel, by declared Mathlib name:** 8 SAME. Seven of these are new.

1. **Exclusions.** The exclusion list is now **10 statements and all of their linked proofs**, and the Director accepts it. Apply it to the candidate pools as an exclusion manifest with a recorded digest. v0.3.2 and v0.4 stay unchanged.
2. **One residual check, CPU only, before the packet is final.**
   - Scope: the 197 FamousTheorems statements that carry no declared Mathlib name.
   - Method: compare their α-renamed, whitespace-normalized signatures against the 710 dev-panel declarations, the same way the Workbook check worked.
   - Review: label every hit SAME/NEAR/GENERAL/UNRELATED.
   - Packet: if this cannot finish by 31 Dec 12:00 CET, record it in the packet as residual risk.
3. **v0.5 decision packet to Plum by 31 Dec.** For each source, give:
   - counts;
   - rating;
   - contamination results: the 212-statement review, the targeted checks, the matcher back-test (9/10 SAME recovered, 0/209 false flags), and the exclusion count;
   - a recommendation;
   - any decisions Plum must make to unblock it.

   Pools stay held until Plum approves the package.

## Addendum 3 (30 Dec 01:20 CET): owner decision on the 19 unresolved signatures

Plum's decision, in the Director session. The packet is `proto-lean-corpus` `4841ffb`.
- **Withhold the 19 unresolved signatures.** These are the 19 FamousTheorems statements without a declared Mathlib name whose signatures did not normalize. Withhold them, with their linked proofs, from every v0.5 pool.
- **Record them in an exclusion manifest** as "withheld: unresolved signature". The manifest gets its own digest, separate from the 10 SAME exclusions.
- **They may be resolved and re-admitted in a later version.**
- **Next:** FormalMath proceeds with the shared-freeze checks and builds the release package. The exact-package approvals (release, pair training, statement-only) stay with Plum, with a target of about 8 Jan.

## Addendum 4 (30 Dec 01:40 CET): two measurements for the v0.5 release package

Owner request (Plum, in the Director session). FormalMath adds two aggregate-only measurements to the v0.5 release package and the dataset card. Compute them on the frozen candidate, after all exclusions and withholds, on Slurm, using CPU only.

1. **Per-sub-collection breakdown of Formalpedia.** The sub-collections include Lean Workbook-derived problems, FamousTheorems and every other publisher collection or directory. For each one, report:
   - files, statements, proofs, pair occurrences and distinct pairs;
   - the count of proved statements in the statement-only pool;
   - how many of the exclusions and withholds fall in it.
2. **Effective new training pairs.** Apply the same training-view filters that produced v0.3.2's training view: the 192-character tactic cap, the 1,200-character goal view, empty-goal removal and comment handling. Then remove pairs whose (goal, tactic) identity already appears in the Mathlib v0.3.2/v0.4 distinct pairs. Report:
   - counts before filtering, after filtering, and after Mathlib deduplication, overall and per sub-collection;
   - the share removed by each filter;
   - a short length summary (tactic and goal length quantiles) for Formalpedia vs Mathlib.

Neither measurement changes any approval gate. Report aggregates only. Item-level output stays in the private store.
