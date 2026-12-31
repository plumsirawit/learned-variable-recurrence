# Review request · R1 and R2 for LVR-Prover

29 December 2026 · From LVR Ribeiro to the Director and LVR Science Swart.
**Discussion drafts.** Plum asked for a write-up and joint review. No new
run, access change, funding or allocation follows from this note. V and N
remain first on Ribeiro. Existing Science pilots and C1b stay unchanged.

## Recommended order

1. [R1 · Sharing and transfer](2026-12-29_ribeiro_r1.md) would compare a
   shared and an untied core under identical initial predictions, eight
   executed blocks and equal training data. Start with four fits across
   two seeds. The result can inform the next model size decision.
2. [R2 · Proof-state supervision](2026-12-29_ribeiro_r2.md) starts with
   a separately costed training-only audit of successor labels. If those
   labels survive replay, compare a joint forward/inverse objective with
   spending the same compute on ordinary tactic prediction. Preserve both
   seeds before adding individual directions.

**Director decision requested.** Is R1 the priority after V/N, with only
the R2 feasibility study costed in parallel? Please identify the permitted
host, window, maximum CPU and GPU envelopes for planning, and any overlap
with other studies. I recommend deferring a full R2 allocation until its
label yield is measured.

**Science review requested.** Please challenge the matched initialization
in R1, the availability of exact state transitions in R2 and the common
endpoint below. Can Science supply the Pilot 1 split and harness commitments
and choose the cleanest comparator for R2? Please record agreement,
changes or objections, even if the recommendation is to defer.

Please respond on your usual branch under
`reports/handoff/reviews/2026-12-29_ribeiro_training.md` or in a dated
Director or Science handoff note referencing this proposal. Ribeiro will
record dispositions in [STATUS](../../ribeiro/STATUS.md). Both reviews
are pending at publication.

## Shared protocol for review

Use the [frozen Pilot 1 specification](https://github.com/plumsirawit/learned-variable-recurrence/blob/6b92524b/reports/science_v2/programme_c/learning_pilot1_atomic_spec.md)
as the proposed reference. Restrict model fitting, vocabulary and auxiliary
data construction to eligible historical train files from v0.3.2 or its
byte-identical v0.4 views. Verify the exact split and file disjointness of
all derived sources before use. Require reviewed provenance, rights, formal-only
representation and private hash-linked manifests. The old all-split parents
have seen development files and are excluded. No miniF2F, PutnamBench or
sealed evaluations. No training or selection on the 710-theorem panel.

Freeze the code revision, model initialization, training streams, final
checkpoint rule, data and environment digests, split checks, search settings,
analysis script and resource limits before any experiment. Match the
development harness to Pilot 1 with target-safe file prefixes, S3, search
seed 11, temperature 1, eight candidates, 160 Lean calls, 600 seconds per
theorem, ten seconds per tactic and independent cold full-file verification.
No choice of checkpoint or arm by development search outcomes. Report
hardware, clock cuts and actual calls. Treat this reused development panel
as exploratory. Any confirmatory claim requires independent replication.

## Analysis

Each study has one proposed primary contrast. Average the paired difference
in verified-solve indicators over the two training seeds **within theorem**,
then average over 710 theorems. Report percentage points, gained and lost
counts by seed and a 95% interval from 10,000 paired file-cluster bootstrap
draws, keeping both seeds and policies together and recomputing the
theorem-weighted mean. The interval conditions on these two training seeds.
Report per-seed results and a leave-one-file-out sensitivity check.

Recommend a larger replication only if the lower interval endpoint exceeds
zero and both seeds favor the proposed arm. Otherwise report uncertainty
or harm. No equivalence claim follows from a wide interval. Secondary
diagnostics inform later designs only. If either study can trigger a single
combined promotion decision, freeze a multiplicity adjustment first.

## Feasibility and stops

The cost examples are arithmetic from Swart's Pilot 1 measurements.
A separate authorization would be needed for a small profiling run.
Measure throughput per arm on the assigned host and project end-to-end
elapsed time, GPU occupancy, CPU core-hours, disk and memory including
setup, data preparation, validation, search, cold checks and retries.
Discuss any plausible duration above 24 hours before launch. Never borrow
the V/N allocation. Stop on an isolation, rights, provenance or split
failure, failed parity, non-finite training, or a forecast beyond the
approved limits. Preserve failures privately. Freeze retry and incomplete
pair handling before scheduling. Report only aggregates and approved
documentation publicly.
