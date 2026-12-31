# January data choice · design for v0.6 using evidence from v0.5

30 December 2026 · Use the upcoming v0.6 as the planning assumption,
conditional on approval, an exact digest, reproducible filtering and
independent screening. No v0.6 data were available for this analysis.
I inspected the public [v0.5 release](https://huggingface.co/datasets/plumsirawit/LVR-FormalMath-v0.5/tree/cc2908630911aac10ec1be246792602032f315da).
The checksum inventory matches the approved digest
`6be0157574a50c8d6817c8428580299842853b62b0fcb67d80b8450bea0b2e4f`.
I verified the card, manifest, all 48 Formalpedia metadata shards and
the pair-training selection, counted the set bits in all 48 membership
maps and compared their shard digests to the inventory. The January
supervised selection contains 67,146,729 occurrences. I used no v0.5
examples for training, fitting a tokenizer, retrieval or search.

## Concentration in the full metadata

Group files by basename, replacing every run of ASCII digits with one
fixed marker. This diagnostic can merge unrelated files and miss related
ones. Do not use it to decide mathematical equivalence or discard proofs.

| Largest groups by pair count | Files | All Formalpedia pairs in group | Share of all pairs | Minimum share in supervised selection |
| --- | ---: | ---: | ---: | ---: |
| First | 852 | 38,609,873 | 54.34% | 51.67% |
| First five | 17,308 | 64,063,033 | 90.16% | 89.58% |
| First twenty | 19,168 | 65,045,854 | 91.54% | 91.05% |

Denominator is 71,058,539 pair occurrences from 39,603 files. The lower
bounds charge **every** omission from the selection (3,911,810) against
the indicated groups. They need no assumption about Parquet row order.
They concern examples before context and target length filters. They do
not describe token weights, FLOPs, or numbers of independent theorems.

Among the 16,030 patterns with positive counts, the five largest are
sensitive to the sampling unit. Here are their expected shares in a
draw from the complete Formalpedia pair view, holding those five fixed.

| Draw probability proportional to | Share drawn from the five |
| --- | ---: |
| Occurrences | 90.16% |
| File count capped at 2,048 pairs per file | 81.89% |
| Square root of each file's occurrences | 74.62% |
| Equal weight per nonempty file | 44.92% |
| Square root of each filename group's total occurrences | 6.00% |

These are reweighting calculations. No learner ran. Per-file caps
alone can leave thousands of related chunks dominating the sampler.

## Does concentration also appear in the formal examples?

I fetched Formalpedia pair shards 5, 21 and 37, one per block of 16,
verified each SHA-256 against the inventory and selection and applied
the little-endian membership bits by whole-shard offset. Of 4,170,381
selected occurrences, 4,027,784 survived the same historical length
projection as the [v0.3.2 comparison](CORPUS_V05.md). Join ordered goals
with a newline, reject blank goals and tactics and tactics longer than
192 characters, retain the final 1,200 goal characters and trim the
action. Count action characters plus EOS. Mask ASCII digit runs in the
resulting goal and action only for the diagnostic below.

| Measurement | Mathlib historical train | Formalpedia sample |
| --- | ---: | ---: |
| Retained occurrences | 957,632 | 4,027,784 |
| Exact model-visible pairs | 779,142 | 1,728,852 |
| Pairs after masking digits | 778,098 | 255,318 |
| Fraction of distinct pairs remaining | 99.87% | 14.77% |
| Occurrences in ten most common masked pairs | 0.047% | 57.76% |
| Occurrences using twenty most common exact tactics | 28.18% | 76.09% |
| Supervised positions from those twenty tactics | 2.90% | 29.06% |
| Tactics of five or fewer characters | 28.98% | 56.05% |
| Goals clipped | 2.10% | 8.35% |

In the sample, the five most frequent filename patterns account for
91.02% of retained rows and 83.26% of supervised positions. Among the
masked pairs, groups with at least ten distinct unmasked variants account
for 63.98% of rows and 34.99% of supervised positions. The three shards
are a systematic spot check. The samples differ in size and provenance.
No population-wide count of mathematical families follows. Numerals
and identifiers can determine which theorem holds and how to prove it.
Masking for training or deleting all but one member would lose information.

## Changes I would ask of the v0.6 producer

1. **Publish a membership sidecar with stable lineage.** Bind every
   occurrence to source revision, upstream problem, generating family
   when known, proof variant, file chunk, declaration, proof step and
   parent action. Link auxiliary declarations and translated variants.
   Preserve missing links explicitly. Keep the original formal payloads.
2. **Separate transfer from interpolation.** Assign whole source families
   before tokenizer fitting, replay, retrieval or synthetic generation.
   Maintain an unseen-family panel and a separate new-instance panel
   inside represented families. Audit numeric templates across splits,
   then inspect ambiguous groups before combining families. Keep the
   existing independent benchmark checks and auxiliary-declaration review.
3. **Make trajectories reusable.** Provide ordered goals before and
   after each action, a path to the root, the exact environment and
   independent whole-proof verification. Distinguish a composite command
   from its nested events, failed branches and no-ops. Keep any formal
   premise signatures available at that point. A student can then practice
   suffixes of checked paths without seeing future declarations.
4. **Price additional data by marginal coverage.** Prioritize new,
   replayable multistep proof families and alternative actions on shared
   states. Report counts per family and source in distinct states, actions,
   supervised positions, context positions and clipping collisions.
   Retain useful repeated arithmetic practice as a separately weighted
   component. Record permission separately for supervised and EI roles.

## What I would test in January

Compare occurrence sampling against a sampler drawing a source, then a
reviewed family with weight proportional to the square root of its distinct
state count, then a state and one verified action uniformly. Match the
source budget, tokenizer, model, seeds, training FLOPs and evaluation
calls. Record the actual loss weight and repeated exposures by family.
Measure independently verified unassisted solves on unseen families,
within-family instances and Mathlib separately. Keep human-reference
loss and multistep solves as diagnostics. A gain confined to new numbers
inside familiar templates does not establish transfer to new families.

Recompute these diagnostics on the exact approved v0.6 selection.
The [v0.5 card](https://huggingface.co/datasets/plumsirawit/LVR-FormalMath-v0.5/blob/cc2908630911aac10ec1be246792602032f315da/README.md)
limits statement-only use to publication. This analysis read no statement
payload or protected evaluation record. An EI pilot needs a separate
approved training role. The December experiments remain on v0.3.2.
