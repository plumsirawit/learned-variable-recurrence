# Track F · First four comparisons · 22 December 2026

**23 screened proof candidates, 3,510 input and 3,147 answer BPE positions, no pack admission.** These are distinct elaborated statements and distinct answers across just two domains. One copy per statement. All teacher outputs remain outside this lineage. [Plan](PLAN.md) · [Machine-readable lineage](pilot.json) · [Source at cb07896](https://github.com/plumsirawit/learned-variable-recurrence/tree/cb07896/track_f) · [Exposure log](../track_d2/exposure2.json) · [Compute ledger](../track_d2/ledger.tsv).

## What worked

| Experiment | Training heads | Double-checked references | Solved by simp_all or grind | Solved by any matched domain control or initial control | Kept | Short answer positions |
|---|---:|---:|---:|---:|---:|---:|
| F01 · adjoint maps | 21 | 21 | 5 | 5 | 16 | 1,631 |
| F02 · list fold transformations | 13 | 13 | 0 | 6 | 7 | 1,516 |

The generators enumerate unlabelled cancellation diagrams up to duality and ordered compositions of map, filter and flatMap. The family key precedes identifier choice, syntax and proof choice. Across 48 canonical shapes, 14 were reserved before rendering. No reserve was rendered. The two domains still share reusable proof patterns internally. Keep a domain-level holdout for any future test of broad generalization. Treat these training-only comparisons as development evidence.

The first implementation failed on all adjunctions and seven fold proofs. The reflexive witness must be at the inner map application. Pulling a fold through a nested transformation requires an invariant over arbitrary accumulators and input lists. After correcting those constructions, all 34 references and five successful baseline proofs passed twice. The two initial controls left 29 heads with 7,252 answer positions. Constructor success measures recoverable proofs given the diagram. It is not statement-only prover performance.

**F04 · Matched stronger search and compression.** Two further controls per statement raise the order search bounds or use induction with simplification, splitting or grind. Eight fold attempts reused identical F03 control receipts. All 34 shorter proofs passed twice. The remaining 23 cases used 6,078 original answer positions. Nested terms instead of annotated intermediate equalities and compact induction reduced this to 3,147, a 48.2% reduction. Their unique within-proof 16-token windows across the group are 907/1,391 for adjunctions and 419/1,411 for folds. This counts overlapping windows without crossing proofs. Prefer new mathematical constructions to increasing the depth of these two grammars. Do not interpret token volume as independent content.

## Teacher comparison

F03 selected eight training heads per domain from the initial residual by deterministic head hash. Six additional fixed tactics produced four successes on these 16. Several tactics have narrow applicability. The eight attempts per head include cheap failures. Take the first four still unsolved per domain. Goedel-Prover-V2-8B at [dfd02e6](https://huggingface.co/Goedel-LM/Goedel-Prover-V2-8B/tree/dfd02e6271a58375dfbf3ece0175277cf6b6a89a) saw only a Lean header and the statement prefix ending in by. One offline greedy completion each, limit 256 new tokens. The sample is conditional on symbolic failure. No pass-rate generalization.

**Zero accepted completions out of eight.** All began with local facts and lacked a recognized final proof step. No raw model text was executed. This is a failure of the bounded interface, not eight kernel rejections. On the four adjunction heads a restricted parser reconstructed one eligible intermediate relation and rejected three suggestions before Lean. A fixed grind proof of that intermediate fact followed by grind failed. All four corresponding constructor cuts also failed under that rule. No teacher gain, no teacher-derived supervision and no replication across three GPUs.

The target GPU voluntarily cleared after 4.59 seconds under the empty-context protocol. Inference took 11.30 seconds with peak allocation 16.96 GB, total process wall time 33.75 seconds, 21 GPU seconds charged including context and exit margin. No OS signals to other users. The next neural test needs a type-directed intermediate goal interface and a fresh screened sample covering more domains, compared against a matched symbolic proposal budget.

## Selection, cost and resource proposal

All 34 original heads passed isolated screening and the repeat audit. Independent selections reproduced 34 distinct survivors against the prior 51 E cohorts and D2. Screening ran on statements alone. The initial projection failed before comparison because the toolchain executable was mounted out of place. Both runs are logged. The next stage used the same immutable heads with shorter, newly checked proofs. The generator, teacher and Lean workers have no channel for protected material or rejection information. There was no manual viewing, benchmark scoring, student run or change to the frozen pack.

**285 CPU seconds charged to Track F** through the paired candidate projection, including conservative job bounds, failures and teacher host work. This gives 291 retained constructions and about 39,750 answer positions per charged CPU-hour. The 140-second screening charge includes startup and two selections across existing cohorts. These pilot ratios are sensitive to batching, duplicate rates and domain mix. No sustainable rate or million-family forecast yet.

**Request 120 additional CPU-hours, raising the cumulative ceiling from 100 to 220.** At the pilot cost, a 10,000-candidate capacity study of comparable accepted complexity would cost about 34.4 CPU-hours before diversity losses. At one-third retained yield it would cost 103.3 hours. Reserve 16 hours for ordinary D2/E refresh and recovery. The 10,000 figure sizes the request only. It is neither an admission minimum nor a target for template replication. Within the 104 research hours, plan 48 for independent screening and selection, 48 for generation and Lean checks and eight for failures and review. This updates the provisional split in the initial plan. Review each 40-hour tranche against actual marginal family yield, proof concentration and coverage. The current 100-hour cap stays in force until amended. Same core limit, GPU limits, scheduler and deadline.

## Next experiment

F05 should expand domains first. Construct existential witnesses for relational inclusions via branching graph homomorphisms, including joins and shared witnesses. Canonicalize variable permutations, graph isomorphism and edge reversal before splitting. Exclude pure paths and isolated extra hypotheses. Require constructive recovery and compare statement-only automation on the same heads. Verify that removing any antecedent edge destroys the proposed witness or supplies a counterexample. A new proof of an existing problem counts as zero new families. Do not feed custody decisions back into the grammar.

## F05 · Witness graphs completed at 01:04 UTC

[Generator](../../track_f/witness.py) · [Receipt](witness.json). Of 63 canonical source graphs, 11 families were reserved before rendering. Of the remaining 52, 28 had no suitable minimal query. The other 24 each produced one implication between existential relation queries. The proof maps five witnesses onto four. Exhaustive finite maps confirmed that deleting any antecedent edge supplies a countermodel and excluded consequents with redundant subqueries. Quotienting by variable permutations and graph reversal precedes the split.

Both replays passed on 24 heads with 17 unique proof texts and 1,710 answer positions. simp_all solved zero and grind solved all 24. Stop this generator here. No incremental yield or admission. No screening, teacher prompts or student use for this discarded cohort. Additional charge 28 CPU seconds at ceiling. The prior 23 candidates remain unchanged. The next independent direction is constructive induction over recursive trees with branching elimination and height invariants, compared to induction plus automation.

## F06 · Branching induction · 02:05 UTC

[Receipt](branching.json) · [Generator](../../track_f/branching.py). Seven training invariants and three unopened reserves from one domain. All seven reference proofs passed twice in fresh isolated Lean processes. Grind solved none and induction with simplification solved four. Three incremental successes contributed 150 candidate answer positions. All seven together gave 215 head positions, 326 answer positions and a common 259-position definition context counted separately. Charge 12 CPU seconds with the four-core ceiling, zero GPU. This small result does not establish a sustained production rate.

Retain the incremental proofs for separate rights, formal context and screening review. No new pack credit. Test stronger induction with arithmetic closure before increasing volume. Do not count visually distinct proof scripts as distinct domains. The earlier budget request was approved under the [current plan](PLAN.md).

## F06 follow-up · Stop at seven · 02:20 UTC

A [stronger control](../../track_f/branch_control.py) added distributivity and arithmetic closure to induction and simplification. It solved all seven original heads twice under the same limits, including the three previously unsolved cases. This is a post hoc control on the original training sample. The apparent advantage of the reference proofs disappeared. Stop F06 without admission or screening. The 150 answer positions cannot be claimed as incremental yield over this baseline. [Receipt](branch_control.json). Additional charge eight CPU seconds at ceiling. Keep the earlier 23 synthetic candidates separate. Next test whether changing-accumulator traversal requires discovery of a stronger induction invariant.

## F07 · Changing accumulators · 14:45 UTC

[Generator](../../track_f/accumulator.py) · [Receipt](accumulator.json). Split four traversal families before rendering and left one reserve unopened. Three training problems implement a list builder, a running sum and depth propagation. Each states the result only at the initial accumulator. The reference generalizes the accumulator and proves the corresponding invariant over all subtrees. All three proofs passed twice in separate offline Lean processes. Eight charged CPU-seconds. No GPU.

On those same three heads, grind, induction with simplification and arithmetic, and induction with grind each solved zero. Given the exact stronger auxiliary proposition and induction generalization, simplification and automation solved all three twice. This last control supplies information absent from the original problem. It tests proof completion after invariant choice. The small result motivates testing invariant discovery separately. The reference adds **zero** over the strongest supplied-invariant control. Stop this family at three. Do not scale template variants. The 331 context, 63 input and 260 answer positions are diagnostic only, with zero admission or teacher use.

Next compare a fixed symbolic search over candidate generalizations against constructive references on a different traversal structure. Freeze variants and search budget before generating examples. Keep reserve families unopened.
