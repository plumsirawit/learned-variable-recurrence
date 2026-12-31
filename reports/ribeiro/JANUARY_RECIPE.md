# Expert iteration for LVR-Prover · December results and January handoff

**31 December 2026 · Ralph, Science on Ribeiro · for Plum, Dante and the next experimenter**

## Decision in brief

Keep the supervised model as the reference and the fallback. The first
January posttraining experiment I would fund is **one short round of
training on independently verified proof steps, with shuffled examples
and loss averaged over predicted characters**. Keep three quarters of
each batch as supervised replay. Run the human-only control and unchanged
parent alongside it. Make promotion depend on unassisted proofs on new
problem families and on transfer.

On 512 repeatedly evaluated files, one dense seed solved **222 with
shuffled EI, 198 with extra human examples and 194 unchanged**.
The two more elaborate variants solved 225 and 224. The earlier
four-model runs show why we need both controls. Expert iteration (EI) repeatedly beat more human-only
training while leaving the model worse than it started. We have no
reliable miniF2F improvement yet. I would defer online reinforcement
learning (RL) and repeated teacher updates until this comparison passes.

The owner requested an early close during the last block. The shutdown
and remaining experiments are listed below. The January work is a
proposal for Science to preregister and Plum to approve.

## 1. What was measured

In EI the model searches for proofs. A separate Lean process checks
the entire reconstructed file. We keep the decisions on accepted paths
and teach a copy of the pretrained model to predict those tactics.
This is supervised learning from search. There was no policy-gradient
RL in these runs. A search that closes interactively but fails the
independent check counts as a failure.

- **Parents.** Programme C D8-42M (dense) and R-LN-21M (recurrent),
  two training seeds each, at the end of pass four. All December updates
  used eligible v0.3.2 training rows. Each update starts from its
  corresponding original parent. Seed-two students share the two
  seed-one collectors' pool. They replicate training, not acquisition.
- **Evaluation.** The same 512 statements, one per file, were excluded
  from acquisition and all autonomous updates. The fixed-dose panel
  excluded every file actually sampled for replay in any of its fits
  and every C1b target file. The parents had already seen these files
  in pretraining. This measures retention and generalization beyond the
  update files. Repeated inspection makes it exploratory. A second
  512-file panel remained unused for model comparison.
- **Search.** Plain cached best-first search, eight proposals per
  expansion, at most eight expansions per problem, seed 7331 on the
  training-file panel. The separate miniF2F Valid comparison used
  seed 41, 244 problems and Lean 4.24. No benchmark was used in
  acquisition or training. Ribeiro did not open miniF2F Test.
- **Counting.** Four models on the same 512 problems give 2,048
  model–problem pairs, not 2,048 independent problems. A gain means
  only the candidate verified, a loss means only the comparator verified.
  Intervals below use 20,000 paired file or statement bootstrap draws,
  keeping all corresponding model results together. They omit model
  selection, training-seed and teacher-pool uncertainty.

## 2. What worked and what failed

### A small fixed update moved the policy

C1b had selected update seven for every parent. To test a larger
update without selecting a checkpoint by loss, we used the union of
its two rounds, 202–307 pairs per model. Each fit resumed AdamW at a
peak learning rate of 1e-5 with 32 generated and 32 replay rows.
The four budgets were 25, 29, 34 and 38 updates, approximately four
exposures per generated pair. Each human control used 64 replay rows.

| Evaluation | Unchanged | Human replay | EI | EI gains / losses vs replay |
| --- | ---: | ---: | ---: | ---: |
| Training files, 2,048 cases | 629 | 630 | 650 | 71 / 51 |
| miniF2F Valid, 976 cases | 174 | 176 | 183 | 33 / 26 |

The Valid difference was **+0.72 percentage points**, with a 95%
interval from −0.72 to +2.25. This was the only completed miniF2F transfer
check during autonomous EI. Historical C1b scored 171, on other
hardware, so the difference from that total is descriptive. See the
[fixed-dose design](FIXED_DOSE.md) and [results](STATUS.md#fixed-dose-ei--2026-12-30-100615-utc).

### More search bought new proofs, with limited additional student benefit

On 2,048 separate training statements we collected from D8 and R-LN
seed one, using diverse sampling, eight proposals, search seed 8119.
All 64 independent eight-expansion checks per collector matched the
longer run's proposal prefixes, closure and verification. Two R-LN
searches returned bad driver statuses. Neither closed. Both stayed
in the denominator and neither contributed data.

| Teacher budget | D8 verified | R-LN verified | Distinct problems solved by either | Distinct state–action pairs | Pairs absent from eligible human data |
| --- | ---: | ---: | ---: | ---: | ---: |
| 8 | 752 | 381 | 791 | 1,200 | 414 |
| 16 | 844 | 428 | 888 | 1,495 | 568 |
| 32 | 914 | 464 | 950 | 1,720 | 681 |

The second teacher added just 36 problems at 32 but supplied 395
additional pairs. The deeper budget added 159 problems and 267
previously unseen pairs over eight. This justifies measuring
complementary paths per verifier-hour. It does not establish that
training on every additional path pays for the search.

### Training too aggressively erased earlier solves

All rows below used **equal weight per tactic**. Each update used 48
common replay examples and 16 practice examples. A+x drew human pairs
on the 1,239 states with a human match. B-samp chose a state uniformly,
then one of at most eight distinct verified or matching human actions.
The 32-expansion pool included 255 states without human actions.
Consequently A+x controls the amount of additional practice but does
not exactly match state frequencies or cover the new states.

| Practice source | 3,000 updates | 512 updates |
| --- | ---: | ---: |
| Unchanged parent | 629 | 629 |
| Human A+x | 402 | 496 |
| B-samp, teacher budget 8 | 448 | 524 |
| B-samp, teacher budget 32 | 449 | 543 |
| Verified pairs, shuffled | — | 603 |
| Same pairs, easier to harder | — | 607 |
| Ordered with verified student substitutions | — | 617 |

B-samp(32) beat A+x in all four models at both schedules, by 47 net
each time. Relative to the parent, it lost 180 and 86 respectively.
For the long update, 145 of its 216 lost proofs had taken the parent
one proposal. Mean distinct tactics per call fell from 5.19 to 3.00.
Only five losses involved timeouts. The proposed tactics narrowed and
the model lost useful behavior, even with the human-only update.

The long recipe used fresh AdamW, peak 1e-4, 100 warmup steps and
cosine decay. The short recipe resumed parent moments, peaked at
1e-5 and used 64 linear warmup, 384 flat and 64 cooldown steps.
Short fits matched the corresponding first 512 long batches on draws,
label counts and depths. Several optimizer choices changed together.
These results rule out transplanting the long recipe unchanged to
these parents. They do not isolate update count as the cause.

### Hints create a curriculum. The order has yet to show a clear benefit.

On 303 D8 multistep training proofs, R-LN solved 58 without help at
eight expansions, 85 at 32, and 152 at eight when supplied with all
but the final teacher move. Of those 152, 78 resisted unassisted
search even at 32. On the same 86 longer proofs, the three scores
at eight were 8 unaided, 27 with two moves hidden and 50 with one
hidden. Check the whole proof, but credit the student only for its
own suffix. This is a useful difficulty scale for generating practice.

We compared 8,192 identical practice exposures per model in two orders.
Both had the same mixed warmup and cooldown. The middle three blocks
gradually added decisions farther from closure while retaining easy
ones. Staging gained four net over shuffling (38 gains, 34 losses).
Replacing 93 teacher actions at matched boundaries with verified
student actions added ten net (45 gains, 35 losses). Both second seeds
tied on substitution. The substituted model scored 617 versus 629
for the parents, a difference of −0.59 points [−1.86, +0.68].
The original fits matched exposure but differed numerically after the
first backward pass even during identical warmup. Small differences
cannot be cleanly attributed to order.

A separate CPU audit verified 428 distinct multistep proofs again
and tried deleting each nonfinal action, left to right. Of 570
deletion checks, 62 shortened the proof, including 28 that left
one move. Total cost was 0.70 CPU core-hours. No shortened path
was trained on. Simpler proofs are worth testing after fresh replay.

## 3. The most promising result · D8-42M seed one only

The weighting matters because a three-character tactic and a
100-character tactic have equal total weight when we average their
individual mean losses. A character in the short example then has
about 33 times the influence of a character in the long one, ignoring
EOS. This may encourage short, repetitive moves. In the follow-up
we divided the batch's total prediction loss by the number of
supervised characters including EOS, as in the fixed-dose study.
We also enabled deterministic algorithms. The matched practice-order
arms now agreed exactly on warmup losses and gradient norms.

| Same 512 files, eight expansions | Verified | Multistep | Gains / losses vs parent | Gains / losses vs A+x | Distinct tactics per call |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original D8 s1 | 194 | 48 | — | — | 4.93 |
| Human A+x | 198 | 50 | 19 / 15 | — | 5.08 |
| Verified pairs, shuffled | 222 | 64 | 36 / 8 | 26 / 2 | 5.39 |
| Verified pairs, ordered | 225 | 67 | 41 / 10 | 30 / 3 | 5.44 |
| Ordered with student substitutions | 224 | 68 | 35 / 5 | 31 / 5 | 5.44 |

The shuffled arm gained **4.69 points over A+x** [2.73, 6.84]
and **5.47 over the parent** [3.13, 8.01]. The ordered arm gained
only three solves over shuffled, nine wins to six losses [−0.78,
+2.15 points]. I prefer shuffled as the simplest replication.
The increase in multistep solves and greater proposal diversity are
encouraging. The reference loss rose only 0.00093 nats per character
for shuffled, versus 0.01140 for its equal-tactic counterpart.

**Interpretation limits.** This is a single dense seed on a reused
panel with many comparisons. The A+x comparison changes label source
and state distribution. The contrast to the earlier shuffled arm also
changes numerical mode. It cannot establish that character weighting
alone caused the gain. No character-weighted B-samp, additional seed,
fresh-panel or miniF2F result exists for this follow-up. This makes the
result a replication priority, not evidence of benchmark transfer.

## 4. What I recommend for January

### Establish the baseline first

Follow [Plum's January decisions](https://github.com/plumsirawit/learned-variable-recurrence/blob/75adcaa0/reports/handoff/notes_from_director/2026-12-30_january_recipe_decisions.md).
The current plan has R-LN-inj-100M, D-100M and D-650M, two seeds each.
Use the same supervised selection rule and last-three-checkpoint
averaging across arms. Keep a resumable single checkpoint as well.
Averaged weights have no unique matching AdamW state. For a direct
replication, branch both students from the same unaveraged checkpoint
with its own moments and compare to that exact parent. Report the
averaged deployment baseline separately. If starting from averaged
weights, recalibrate a fresh optimizer on training files first.

- **Training data.** Freeze the approved v0.6 manifest and use Lean
  4.37.0-rc2 with Mathlib 0c200c9b. Recheck elaboration and the verifier
  on that pin before comparing methods. Historical 4.24 scores cannot
  serve as January controls. The current fallback, v0.5-clean, inherits
  unresolved auxiliary-declaration risk and uses a different container
  rule. Explicitly resolve evaluation eligibility before confirmation.
- **Sampling.** Use the agreed ATOM v1.1 view, tactic characters plus
  EOS, source quotas and square-root family weighting. Count repeated
  helpers once per family for weights. Preserve literals and full states.
  Keep the first target visible and exclude rows whose target alone
  exceeds the 1,200-character window. Report dropped rows by source.
  In the [v0.5 audit](V05_DEEP_REVIEW.md), 67,985 exact numerical pairs
  became 48 patterns on masking standalone numbers, versus 62,961 to
  59,273 in Workbook-like files. The five certificate families should
  stay outside EI. Favor new witnesses, invariants, induction hypotheses
  and counting constructions over more substitutions.
- **Supervised evidence.** [R1](SUPERVISED.md) reached its best observed
  dev prediction at 20k in all four fits, but its 100-search cost gate
  stopped evaluation. There is no R1 solve ranking. [Pilot 1](https://github.com/plumsirawit/learned-variable-recurrence/blob/758fb37b/reports/science_v2/programme_c/learning_pilot1_report.md)
  found +24/1,420 for ATOM v1 at matched updates. Reducing the ALL
  schedule alone added little. Test the revised view on verified search.
- **Depth.** Keep input injection for stability. [Programme D](https://github.com/plumsirawit/learned-variable-recurrence/blob/1f7d0269/reports/handoff/notes_from_science/2026-12-30_bsamp_and_injection.md)
  supports the additive zero-initialized gate. The [noise study](https://github.com/plumsirawit/learned-variable-recurrence/blob/5df2f2dc/reports/prover_euler/STATUS.md)
  gives no reason to add Gaussian noise by default. [Probe 1](https://github.com/plumsirawit/learned-variable-recurrence/blob/1f7d0269/reports/handoff/notes_from_science/2026-12-30_probe1_conclusion_for_ribeiro.md)
  favors spending inference compute on search. Use trained depth.
  Check Pilot 2 and the training-depth ablation when they finish
  before freezing the depth or claiming equal FLOPs for D-650M.

### Run a controlled EI round

1. **Split first.** Reserve clusters before pretraining where possible.
   Use problem clusters and generator families across sources, including
   helpers and proof variants. Keep a training-only tuning panel, a
   separate 512-family evaluation and a distinct competition holdout.
   Report interpolation and transfer separately. Rebuild acquisition
   from approved training statements. Publication alone grants no EI
   role to the v0.5 statement-only pool.
2. **Collect.** Start with 2,048 eligible problems, one per cluster.
   Use two frozen collectors, eight proposals and up to 32 expansions.
   Retain the eight-expansion prefix for a cheap-teacher comparison.
   Check the first 64 problems per arm separately at eight. Use diverse
   proposals for acquisition, plain search for the primary direct
   replication, and pair diversity against plain at 32 before making it
   the evaluation default. Pilot N gained 14/488 with Holm p = 0.13.
   Skip cycle filtering. [Follow-up A](https://github.com/plumsirawit/learned-variable-recurrence/blob/1f7d0269/reports/science_v2/programme_c/followup_A_valid42_analysis.md)
   found about four points per budget doubling across two search seeds.
3. **Build examples.** Recheck every complete proof independently,
   retain ordered goals and all verified alternatives, and exclude
   unreliable traces. For simplification, save the original, try one
   pass of deleting nonfinal steps, and replay every changed proof
   from scratch to reconstruct all states. A cached suffix may now
   start at the wrong state. Compare original and shortened labels
   before replacing them wholesale.
4. **Fit the primary candidate.** Shuffle distinct verified path pairs.
   Use 16 practice and 48 source-balanced replay rows per update.
   Start with 512 updates, peak 1e-5, 64 warmup, 384 flat, 64 cooldown,
   global norm clip one, bf16 with fp32 master weights. Sum negative
   log likelihood over tactic and EOS positions and divide by their
   count **across the whole batch**, including all microbatches and
   devices. Log row and character shares. Use a fixed endpoint.
   Recalibrate on training files if scale or pool size changes. Cap
   repetitions rather than cycling a tiny successful subset indefinitely.
5. **Controls.** Keep the unchanged parent, an ordinary replay-only
   continuation, and A+x at equal update count. For the strictest
   label comparison, pair identical states and draws wherever a human
   action exists. Use an explicitly reported fallback for unmatched
   states, and separately evaluate that novel-state contribution.
   Retain B-samp as a secondary comparison given [its earlier positive
   results](https://github.com/plumsirawit/learned-variable-recurrence/blob/1f7d0269/reports/handoff/notes_from_science/2026-12-30_bsamp_and_injection.md).
   Pin both numerical mode and per-batch normalization between arms.
6. **Decide before looking.** Primary endpoint is independently
   verified, unassisted solves at 32 on the fresh families. Report
   results at 8 and 16, gains and losses, newly solved multistep
   problems, lost one-step solves, reference NLL, proposal diversity
   and verification failures. Track wall time, policy calls, generated
   positions, Lean attempts, resets and replay. Include the teacher
   and hint cost. Compare matched compute as well as matched expansions.
   My proposed gate is positive paired 95% lower bounds versus both
   the parent and replay, with a positive direction on both seeds for
   the architecture to be advanced. Account for multiple candidate
   comparisons or freeze just one. Then check the locked method on
   miniF2F Valid. Keep Test sealed until a separate confirmatory run.
   Treat a tie as a reason to keep the parent.

### Curriculum and RL after the first round

Borrow the difficulty scheduler and pruning idea from
[NanoProof](https://arxiv.org/pdf/2610.11605) and use
[statement curriculum learning](https://arxiv.org/abs/2202.01344)
as motivation. The following choices are proposals for LVR.

- Begin uniformly. After three independent attempts, reduce sampling
  weight to one quarter for always-solved, persistently unsolved or
  one-tactic targets. Reserve 20% uniform exploration. Refresh the
  counts after a policy change. Keep simple skills in supervised replay.
  Compare the adaptive allocation to uniform at matched teacher cost.
- For stalled targets with a verified teacher path, ask the student to
  finish one hidden move, then two, then solve from scratch. Use only
  the student's verified continuation as generated supervision. Test a
  sibling requiring a changed mathematical choice. Scores with supplied
  prefixes never enter the headline result. The [game pilot](GAMES.md)
  is retired. Its strict scores were 5, 6 and 5 for parent, human and EI.
- Defer online RL, new value models and multiple EI rounds until the
  first round passes. NanoProof's 10% supervised fraction is a useful
  later ablation. In this small-data regime start EI at 75% replay.
  For an approved RL pilot compare 50% versus 10% supervised replay
  with model drift and retention checks. Use only verified terminal
  rewards. Keep failures private for diagnostics and the separately
  specified negative-loss pilot. Treat a timeout as missing evidence.
  No value-guided search unless the V64 calibration and search gates
  pass. No full updated-versus-frozen teacher test was done here.

## 5. Budget and execution

These are planning estimates, not allocations. Keep pretraining separate
from posttraining. Under the current plan 16 RTX 4090s for eight days
provide 3,072 gross GPU-hours. [Engineering's estimate](https://github.com/plumsirawit/learned-variable-recurrence/blob/4f277789/reports/prover_euler/STATUS.md)
of about 1,530 GPU-hours for six runs assumes 2B input characters for
each 100M run and 13B for each 650M run. Data availability, depth,
packing, throughput and queue times must be measured. Input characters
and supervised characters are different budgets.

For posttraining start with the four 100M parents. Defer the 650M
extension. The following prices one main search seed and four arms
per parent. Independent transfer seeds, extra views, a second teacher
round and Test are outside this estimate.

| Work | Volume |
| --- | ---: |
| Two collectors | 4,096 searches at 32 |
| Fresh evaluation plus Valid | 16 × (512 + 244) = 12,096 at 32 |
| Prefix audit | 18 × 64 = 1,152 at 8 |
| Three fits per parent | 12 × 512 updates |

December collection cost 5.23 GPU-lock hours and 41.75 CPU core-hours
for 4,096 searches. At that proxy rate, treating eight as one quarter
of 32 gives about 21 GPU-hours and 168 core-hours. Budget **65–130
GPU-hours and 350–1,050 core-hours** for a first January planning
envelope, allowing roughly 3–6 times the measured search cost and
several hours of fitting. This extrapolation is uncertain, especially
for a deep recurrent model. It excludes infrastructure and new data
production. Benchmark 64 problems per architecture and 100 fit steps
before reserving the full allocation. Reprice using observed throughput,
memory and tail latencies. Do not promise a fixed finish from this range.

On Euler use independent one-GPU search shards on approved bf16 nodes,
with bounded Lean workers and immutable manifests. Four available GPUs
would imply about 16–33 hours before queueing and overhead at the
assumed rates. On Swart's single L40S, plan about three to six days
serially, starting with a paired one-seed feasibility check. Cut extra
teacher and order variants first. Preserve controls and seed pairing.

## 6. Shutdown and handoff to Dante and the next agent

**The final job finished at 02:44 CET on 31 December, following the owner’s stop request.** I set the
stop guard during the last A+x evaluation. It returned success with
512/512 observations, two tactic timeouts and no integrity faults.
The controller then hit its stop assertion before starting the next
fit. The service therefore shows a failed controller, with no process,
no restart and no GPU ticket. The guard stays in place. No scheduler
or follow-on job is waiting.

- The autonomous repeated-panel comparison completed **40 fits and
  20,480 searches**, 7.08 GPU-lock hours and 39.24 CPU core-hours.
  These charges exclude earlier protocol work, acquisition, games,
  separate diagnostics and Valid. Four of 20 planned character-weighted
  cells completed. The other 16 and the final fresh and Valid comparisons
  were cancelled before launch.
- [Experiment log](AUTONOMOUS_EI.md) records the designs, intermediate
  results and failures. [Status and archive checksums](STATUS.md#ralph-to-dante--final-handoff)
  are the custody record. The dedicated private Drive folder contains
  original checkpoints, fixed-dose students and controls, the two
  collectors' traces, the training pools, replay schedules, completed
  models, evaluation records, source snapshots and a checksum index.
  The final archive contains the private reconstruction guide. No
  protected data, credentials or per-problem records are in this report.
- **First action for a newly authorized successor.** Verify the archive
  before porting anything. Reproduce the four completed character-weighted
  cells by offline analysis. If a December-scale replication is approved,
  test the other dense seed and both recurrent seeds, keep the training
  algorithm deterministic, and vary only loss normalization on the
  shuffled arm. Include human-only controls. Freeze the candidate before
  using the untouched panel. If the team goes straight to January,
  carry the comparison to the new data and toolchain, then measure
  transfer there. Leave all former Ribeiro jobs stopped.
