# Programme C engineering preparation · 22–24 December 2026

**Decision acknowledged. Preparation only.** The director adopted A → B → C with all six arms principal. The scientific goal is a paired investigation of recurrent computation in formal reasoning and a reproducible Lean prover. Negative and inconclusive outcomes are acceptable. [Design and provisional costs](../../handoff/engineering_to_science/2026-12-22_42m_director_consultation.md) · [Science interface request](../../handoff/engineering_to_science/2026-12-22_programme_c.md).

## Scope and authority

Zahedi owns engineering, custody, performance and portability. Claude on swart owns scientific semantics. No B2 allocation or Euler access. Preparation stops by **24 December 2026 23:59 CET (22:59 UTC)** or earlier applicable limit. Up to six aggregate GPU-hours, 280 cumulative CPU-hours including prior work, 32 concurrent cores, 150 GiB additional private scratch. Preserve reviews at 140, 180, 220 and every 40 further CPU-hours through the ceiling. Preserve STOP, revocation, occupancy, job limits and the separate existing scheduler. Only throwaway preparation calibration may use D8-84M above 50M. No principal runs, protected evaluations, releases, external agents or revival of closed work.

## Initial readiness · 16:59 UTC

| Component | Evidence and next gate |
|---|---|
| Reference | [Science bb9cb9c](https://github.com/plumsirawit/learned-variable-recurrence/tree/bb9cb9c) reviewed. Pin executable interface and test all six shapes. |
| Human data | Historical 504,596 pairs are outside the eligible lineage. Rebuild from explicitly cleared training files. Measure actual supply, independent of the 350k–480k estimate. No inherited vocabulary, held data, BPE pretraining, generated examples, retrieval or EI. |
| Hardware | Three L40S cards with 46,068 MiB each, driver 615.71.09, occupied at inspection. Local scratch reported 4.5 TiB available. No Programme C GPU work yet. |
| Reproduction | Require deterministic paired orders, global label normalization, cold restart identity, recurrent RNG and held-out train-only harness parity before requesting launch. |
| Deployment | Prepare independent single-GPU manifests and offline array templates. L40S is the current calibration target. 4090 and RTX PRO 6000 capacity and performance are unknown. No Euler jobs or login. |
| Operations | Track E geometry passes each report 511/533. Compare identities before further verification. No active production workers. No new D2 admissions. CPU 125.50 hours, review 140. Reasoning scheduler active. |

## Decision for 24 December

Request a separate owner decision on exact snapshot, measured rates, allocation and stage caps after calibration. Provisional cumulative GPU ceilings for A/B/C are 60/96/120 hours and cumulative CPU ceilings 520/700/800 hours. All preparation charges count toward these totals. The two paired training seeds per arm and two paired searches per selected endpoint would yield 12 fits and 24 searches. A third seed across all six requires later approval. Hold principal execution pending that decision.

## 17:06 UTC · Supply and padding are material risks

[First census](census.json) and [second pass with inventory](inventory.json) agree on every shared field. [Reconstruction](../../../track_d2/programme_c/census.py) uses the Science file split, SHA-256 trace manifest 68bfe91f, Mathlib 0c200c9b and both verified v7 copies (manifest 5b3c5297). Each included training file matches its original path, blob and trace. The pilot joins line and declaration name to a cleaned exact screened whole-proof digest and requires the stripped action to occur in the proof. All counts are offline candidates. **Zero Programme C grants yet.** Verify exact action provenance, source/trace rights, human demonstration scope, benchmark exclusions and structural families before fitting or feeding a student. Keep held files and protected scoring closed.

* Among 3,760 trace pins, leave 213 D2 hold files unopened. On 3,547 other files there are 231,982 raw steps, of which **223,321** pass the Science nonempty and 192-character test. These comprise 77,706 from the D2 supervision split and 145,615 in the dense split. This upper bound comes before deduplication, F2, role and custody checks. Dense grants alone do not admit actions. Even the lower 350k target needs at least 126,679 additional steps from outside this pool.
* The narrow join to 12,044 v7 whole parents finds 21,255 trace occurrences. Science filters remove 503, then F2 or missing literal action span holds 2,842. Remaining 17,910 occurrences contain **17,856 distinct pairs**, 17,782 goals and 12,418 tactics from 6,125 declarations. The 6,125 normalized header keys are a proxy until compiled type grouping.
* Deduplicated raw payload is 5,146,998 UTF-8 bytes and 4,575,322 character positions. Retained goals have 3,972,235 characters. Labels are 577,407 tactic characters and 17,856 EOS. SEP accounts for another 17,856. Of 17,856 goals, 36 truncate (0.202%). A fresh threshold-20 frequency census gives 271 IDs including controls, with 402 goal and 20 tactic unknowns (0.0101% and 0.0035%). No historical vocabulary was loaded for encoding.
* One deterministic shuffle at batch 64 requires 16,417,280 padded positions for 4,585,354 real positions (72.1% padding). Length sorting within shuffled windows of 1,024 gives 5,440,704 positions (15.7% padding). For comparison, benchmark sorting **within** each fixed global batch into length-aligned microbatches first. This preserves the update membership and recurrent draw. Reordering across batches would change optimization and needs an explicit common protocol. Replace the consultation's assumed 512 positions per example with actual batch cost after calibration.
