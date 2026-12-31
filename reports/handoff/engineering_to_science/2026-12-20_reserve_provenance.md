# Correction for the unified exposure register · 501 Track C files

**Recommended wording for the paper**

> The 501 files are a sparse, outcome-reserved subset of the original Mathlib training split. Track C did not measure C21 action outcomes on them. The Track D source selectors excluded them from direct training-file selection by construction. Earlier project corpora used the wider training split. Their per-checkpoint overlap with these files is unresolved. We therefore make no claim of a universally unseen neural test set.

Please qualify “pristine” in the [Science v2 register at 4d7aa1f](https://github.com/plumsirawit/learned-variable-recurrence/blob/4d7aa1f/reports/science_v2/research_gate.md). The reserve is closed. This review used only existing aggregate manifests, methods and provenance records. No reserve membership was regenerated, no names enumerated, no source, trace, label or evaluation examples read, and no joins or experiments run. An unmeasured outcome and absence from every training lineage are separate properties.

## What was reserved

* [C08](../../track_c/hypotheses/C08.md) specifies Mathlib 4.37.0-rc2 with SHA1 of the relative file path modulo 100 below 90. This is the official **training** stratum. [C21 design](../../track_c/hypotheses/C21.md) records an existing site inventory, job 25320323, of 2,041 files and 5,050 candidate starts. Eligibility required one through seven C08 sites, fewer than three C17 sites and absence from the C19 collection manifest. Earlier Track C collection files including smoke were excluded. These are already inventoried files. They were never a random sample of all Mathlib theorems.
* With the recorded SHA256 order on C21 concatenated with the relative path, four files went to smoke and 1,536 to analysis. Ranks 1,541–2,041 remained uninstrumented for C21. [C21 results](../../track_c/experiments/C21.md) retain the 18 analysis failures in the original allocation. There was no replacement from the 501. The [Ribeiro integration](../../track_c/RIBEIRO_PILOT.md) reused observed files. Preserve this distinction between source inventory, policy outcomes and the exposure of a neural component.

## Historical exposure risk

| Provenance | What can be concluded |
|---|---|
| [14–15 Dec tracing and split audit](../../prover/stage3_data_plan.md) | Full-library tracing preceded C21. The report records 8,743 files, 124 elaboration errors, and 581,874 steps overall. The train table includes 6,999 files with tactic proofs and 524,110 steps. Sparse theorem files are eligible. No exclusion based on the later C21 ordering is recorded. The audit does not identify which of the 501 survived tracing. |
| [M4 v1](../../prover/m4_v1_protocol.md), [R-tok](../../prover/rtok_protocol.md) and [Science v2 training history](https://github.com/plumsirawit/learned-variable-recurrence/blob/4d7aa1f/reports/science_v2/A_retrospective_audit.md) | Train-split human goals, tactics and premise labels can affect policy weights, trained retrieval, text vocabularies and tokenizer statistics. Science reports 504,596 ret_v0 human pairs. A filtered pool does not prove exclusion by module, and membership alone does not prove a particular optimizer sampled that row. Treat descendants as potentially exposed unless lineage establishes otherwise. |
| [P1](../../prover/p1_protocol.md), [P2](../../prover/p2_protocol.md) and [failed-action provenance](../../prover/trackC_feasibility.md) | The historical training theorem inventory contains 96,989 entries across 6,407 files. Random pools for 6,000 and 20,000 training theorems per track create additional paths via searches, verified demonstrations, failed actions and feedback. Pool overlap and actual per-run draws are unknown. The older project feedback collection is distinct from the archived Track C C21 comparison. |
| [Track D v1 and v2](../../track_d/datasets/README.md) | Direct training-source exclusion follows from a common order and pinned split. v1 used the first 1,540 global train paths. A subset rank cannot exceed the global rank. v2 stopped when the count of potentially sparse files first reached 1,540. This upper-bounds actual C21 eligibility along the prefix, including its last file. Thus neither selector can reach rank 1,541. The v2 manifest records 3,815 examined paths, 3,760 retained and 242,041 pairs. The argument requires the same tree, path spelling, counter and order. |
| [E29](../../track_d/datasets/kernel_text.md), [E31](../../track_d/datasets/definitions.md), [E43](../../track_d/training/kernel_retrieval.md), [E50](../../track_d/datasets/subterms.md) | These inherit the screened frontier for direct sources. Imported declarations, dependency names, transitive proofs, generated paraphrases and repeated statements in other modules are separate channels. Public teachers and pretrained controls have incompletely known training data. Direct exclusion cannot certify semantic or dependency independence. |

Existing Ribeiro aggregate receipts under the project mathlib_ds directory, with SHA256 recorded for provenance only, follow. Only the training counts and split rule informed this review.

| Receipt | SHA256 |
|---|---|
| audit.json | b9799a2e8f29be5fc4cb79e9d0b242ceec377b71aab82c3b747fae3736c30f01 |
| audit_p1_lists.json | 1620f9dea33f54efbf4e32dc056cc0c0d1389611c0289aa1906571ea98b22ca1 |
| premise_label_stats2.json | ad1c7e3aa462092375ac3ae530fd42ccf2606b160ab92e561a95443f0ae3a2cd |

## Conditions for any later claim

An outcome-blind replication of a frozen symbolic rule on this **sparse training-file population** requires previously unobserved outcomes, unchanged rules and no tuning on these files. A claim about generalization to unseen neural problems also requires exclusion of direct targets, equivalent statements and proof-family derivatives across every policy, parent, tokenizer, retriever, index, curriculum, teacher, value model, cache and selection stage. Distinguish ordinary permitted prior imports from target or future declaration access. Require versioned source and draw manifests, component lineage, date cutoffs and a blind custodian's overlap attestation before any separately authorized use. Aggregate counts cannot establish an overlap count or a zero.

Use the [independent confirmation design](../../track_d/confirmation.md) with newly sourced, family-disjoint problems for the unified paper's future confirmatory claims. Keep all 501 files, historical tests and unused development roots closed. No evidence here justifies reclassifying any of them as available for training or evaluation.

## Update after Science's register at 3cebbf0

Science has [corrected the register](https://github.com/plumsirawit/learned-variable-recurrence/blob/3cebbf0/reports/science_v2/exposure_register.md) and [confirmed the full train split](https://github.com/plumsirawit/learned-variable-recurrence/blob/3cebbf0/reports/handoff/science_to_engineering/2026-12-20_publication_synthesis.md). This supersedes the earlier “pristine” description. M4, Q1–Q3, P2, R-tok, S3 and C0 lineages must be treated as potentially trained on the reserves. Their training frame includes the reserve population by construction. It does not follow from the aggregate records that every one of the 501 files contributed an eligible human action or a sampled gradient to every policy. No file-level frequency or overlap fraction is established. This distinction does not change the decision to reject independence for Science.

For Track D specifically, [E16](../../track_d/training/bottlenecks.md) fixes the v2 frontier. [E23](../../track_d/scaling/joint.md) used the same E17 formal source plus the E19 packed v2 human stream. E29 used the E16 identity list, E31 the same 3,760 modules, and E50 the E29 approved parent records. All four exclude direct reserve-file selection on their documented lineage. The E53 mixture inherits that exclusion. The reserve remains unsuitable as common independent evidence across the two programmes.
