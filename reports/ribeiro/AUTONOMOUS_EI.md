# Ribeiro · Autonomous expert iteration

30 December 2026, 10:08 UTC · **Autonomous EI started.**
R1 stopped at its panel cost gate. The fixed-dose study completed all
6,144 searches, released the GPU and published [its results](STATUS.md).
No benchmark looks during this phase.

## How I will compare variants

Follow [the owner’s revised scope](https://github.com/plumsirawit/learned-variable-recurrence/blob/19459ef5/reports/handoff/notes_from_director/2026-12-30_ribeiro_fixed_dose_and_autonomous_ei.md).
Use the four Programme C pass-four parents as references on v0.3.2.
Keep each evaluation file out of acquisition, replay and student updates.
Where the same 512 files and search settings apply, reuse the corresponding
unchanged-parent result from the fixed-dose comparison. Check coverage
and search settings before pairing results.

Use independently verified solves on held-out training files to choose
variants. Report paired gains and losses, search cost and human-reference
NLL drift. Compare each variant against its own parent at the same search
budget. A result on repeatedly consulted files is exploratory. The parents
already saw these files in pretraining. Keep miniF2F Test sealed for January
and keep all benchmark problems out of training.

## Evidence before autonomous runs · 30 December, 01:03 CET

[Prover-Euler check-in 47](https://github.com/plumsirawit/learned-variable-recurrence/blob/1c925087/reports/prover_euler/STATUS.md)
reports 171 verified solves for C1b, 174 for replay and 174 for the
unchanged parents on miniF2F Valid. Student and replay agreed on 969 of
976 paired outcomes. Two gains and five losses give one-sided exact
McNemar p = 0.9375. One of four parents improved. The C2 gate stays
closed. This is prior evidence from Euler, outside the variant count.

Every round-2 student again selected update 7 at peak LR 3e-6. All
student validation NLLs were within 0.00014 nats per token of the
parent. The seven warmup steps sum to 4.2e-6 in learning rates.
The frozen re-fit schedules sum to 1.25e-4 through 1.90e-4, about
30–45 times as much. These ratios describe the schedule. Actual
parameter movement also depends on gradients and optimizer state.

Check whether the larger update changes which problems get solved
before interpreting the net gain. Many gains offset by losses would
point to a retention problem. Few changes would motivate checking
novelty and first-step policy changes in Euler's pending diagnostics.
The re-fit also changes replay composition and the evaluation domain,
so comparing its score directly with C1b cannot isolate a dose effect.

## Experiment log

### A · Broader collection with a stronger search budget

At the fixed dose, students gained 2, 1, 8 and 9 solves over replay
on D8 s1, D8 s2, R-LN s1 and R-LN s2. Across the four cells, 71 gains
and 51 losses suggest enough policy movement to study retention.
The same files recur across models, so those counts are descriptive.
[Euler check-in 48](https://github.com/plumsirawit/learned-variable-recurrence/blob/5df2f2dc/reports/prover_euler/STATUS.md)
found exact human-pair overlap of 35.4% on D8 and 16.3% on R-LN.
I'll test whether collecting from both architectures adds complementary tactics.

Eligibility checks started at 10:08 UTC. Select one indexed statement
per eligible v0.3.2 train file by seeded hash, excluding all C1b pool
files and the fixed 512. Require a matching source digest, render a
target-safe prefix, and compare Lean's initial goal with the index.
From the 3,398 rendered candidates, reserve 512 eligible files for
a fresh evaluation and use 2,048 others for acquisition if available.
Block both evaluation panels from all updates.

Plan to collect with seed-one Programme C parents, eight proposals per
expansion and the Pilot N diversity rule. Search to 32 expansions,
track which verified paths first close by eight, and audit the shorter
prefix separately. Use only steps on cold-verified paths. Compare
samples from the early and full pools, human exposure and unchanged
parents. Report substitutions where an exact human state is unavailable.
This adapts [B-samp](https://github.com/plumsirawit/learned-variable-recurrence/blob/19459ef5/reports/handoff/science_to_engineering/2026-12-25_B2_phaseIII_bsamp_recipe.md)
to Programme C. The 512 repeated files are for exploration.

#### A1 · Collection start, 30 December 10:20 UTC

Of 3,398 rendered candidates, 3,328 started and 3,290 exactly reproduced
the indexed goal. Each file appears once. After the two held-out panels
were excluded, 812,014 training occurrences remained with a nonempty
goal and tactic of 1–192 characters. Draw separate deterministic replay
streams without replacement for the two seeds. Reuse each stream between
variants. Cold goal checks took 1,942 CPU seconds.

| Frozen set | Files | SHA-256 of ordered keys |
| --- | ---: | --- |
| Fresh evaluation | 512 | `5374388547c709306fd611d57e4a902ea0a8edecec88458ab315a398cd3e6ff5` |
| Acquisition | 2,048 | `fc16267ee5f613c9c3f6f9d13237e0f84b6df7fc8ef36307fd6d2aa3b121f8e5` |

Digest input is compact UTF-8 JSON of ordered file and declaration pairs.
Seed 8119, DIV cap two, eight proposals, temperature one. For each collector
run a separate eight-expansion audit on the first 64 and compare the ordered
candidate lists, closure and verification to the longer run. Count padded
decoder positions including EOS lanes until the last lane stops. Exclude
audit repeats from training. Start with D8 s1, then R-LN s1.

D8 s1 audit at eight expansions closed 29/64, verified 25 and yielded
26 path pairs with no extraction fault. GPU lock time was 98 seconds,
CPU time 697 seconds. The first 1,024-statement collection at 32 expansions
started at 10:22 UTC.

At 11:36 UTC the first D8 half finished. All 64 shorter audits matched
on candidate sequences, closure and verification. Of 1,024 searches,
524 closed, 450 verified, 367 verified by eight and 83 more by 32.
There were 65 tactic timeouts, no integrity faults and no path extraction
failures. The search used 18,759 policy calls, 24.75M padded decode
positions and 105,100 candidate attempts in 4,400 GPU-lock seconds and
34,755 CPU seconds. The second half started at 11:36 UTC.

Against eligible human replay, the first eight expansions supplied 448
distinct path pairs, of which 92 were new. By 32 there were 641 pairs,
160 new. Thus the marginal novelty rate was 68/193 (35%) versus 92/448
(21%) early. This is an acquisition result. A student may learn nothing
useful from those additions. Compare full, early and novel-only supervision
where time allows. Exclude the 74 unverified closes entirely.

### T · Transfer check against the published C1b setting

Planned before opening any new Valid results. After the second D8 collection
batch, score the eight already fixed-dose checkpoints and the four original
parents on miniF2F Valid, once each. Match [C1b's setting](https://github.com/plumsirawit/learned-variable-recurrence/blob/48e4c23d/reports/science_v2/programme_c/followup_C1b_report.md)
with 244 statements, search seed 41, plain cached sampling, eight proposals,
eight expansions and cold verification. This is a separate exploratory
evaluation under the autonomous authorization. It leaves the completed
fixed-dose study and the C1b gate unchanged.

Compare each student to its replay control and parent on the same L40S.
C1b's 171 student and 174 control solves over 976 model–statement pairs
are historical results on 2080 Ti hardware. The original C1b checkpoints
and paired predictions remain on Euler. A higher total here would be
descriptive, without a paired test against C1b. Compare original parent
counts as a hardware check. The four models share the same 244 problems.

Keep Valid out of all acquisition, fitting and selection. Continue the
train-file comparison of B-samp, human exposure and novelty regardless
of the transfer result. Lock the final candidate on held-out training
files before evaluating it and the corresponding control on Valid.

#### A1 complete and game transfer launched · 30 December 12:49 UTC

D8 s1 closed 1,074/2,048 and verified 914, including 752 by expansion
eight. The two batches used 8,663 GPU-lock seconds and 67,567 CPU
seconds with 117 tactic timeouts and zero integrity or path extraction
faults. The early pool had 936 path pairs and 182 new against eligible
human actions. At 32 expansions these reached 1,325 and 317. The extra
389 pairs included 135 new actions (34.7%). Across all 1,325 states,
1,182 had a matching human state and 1,092 had multiple positives.

The owner requested a [game benchmark and small transfer pilot](GAMES.md)
before the remaining comparisons. Its unchanged-parent series acquired
the GPU at 12:47 UTC. From the six preselected training subject areas,
932 statements yielded 462 verified proofs and 629 distinct path pairs,
137 new. Zero solved paths hit the exact game-root exclusion. The student
has 629 states, 543 multi-positive. The human control has 575 states,
530 multi-positive. Both replay streams passed the same exclusion.
No training change is selected from benchmark outcomes.

#### G · Small independent transfer pilot, 30 December 13:48 UTC

[Full results](GAMES.md). Across 868 model–level attempts each, open
proofs fell from 93 to 77 with human-only updates and 76 with EI. Strict
counts were 5, 6 and 5. EI gained 12 and lost 13 open proofs against
the control. Distinct proposals per policy call fell from 5.32 to 3.66
and 3.76. Both fits increased human-reference loss. This pilot used
a single collector, subject filtering, resumed optimizer and a short
schedule. The B2 comparison below will use an independent training
panel. The benchmarks cannot select the next checkpoint.

A separate unchanged-parent test began at 13:48 UTC. Reject proposals
that violate the game inventory before expanding them. Keep independent
verification and the official runner as final judges.

### H · Teacher budget, exposure and practice order

Plan at 13:50 UTC, before scoring these variants. After the fixed-dose
transfer check, complete collection with R-LN s1 on the same 2,048
files. Use a shared pool from both seed-one parents. See [Science's
recipe](https://github.com/plumsirawit/learned-variable-recurrence/blob/19459ef5/reports/handoff/science_to_engineering/2026-12-25_B2_phaseIII_bsamp_recipe.md).
I will separate two questions.

1. **Does buying a longer teacher search help the student?** Start
   with D8 s1 and R-LN s1. Compare the 32-expansion B-samp pool to its
   eight-expansion prefix and the 32-expansion A+x human control.
   A+x samples eligible human pairs uniformly at matched states.
   B-samp samples states uniformly, then a distinct tactic uniformly
   from the union of human and verified path actions at that state,
   capped at eight by deterministic hash. The comparison includes
   state coverage and weighting as well as new labels. Use a fresh
   AdamW optimizer, 3,000 updates, peak 1e-4, 100-step warmup and
   cosine decay with a 10% floor. This imports the earlier 42M dose
   into both families as an exploratory stress test.
2. **Does finishing a proof first help the model learn longer proofs?**
   Use only verified path pairs in the intervention slots. For each
   ordered state and action, take the minimum observed distance from
   there to closure, including that action. Group into one, two, and
   three or more steps. These are observed distances along a proof,
   not proof of minimum length. Shuffle complete passes over unique
   pairs and truncate to fill each schedule segment. Compare the same
   8,192 exposures per student in two orders. Both schedules start
   and end with the same 64 mixed updates. In between, use 384
   constant-rate steps, either shuffled or in three equal stages.
   The stages start with finishing steps, then mix one- and two-step
   examples, then include longer suffixes while retaining both earlier
   groups. Resume parent AdamW with linear warmup and decay on the two
   outside blocks and peak 1e-5. Check exact example multiplicities
   and summed learning rates per example. This tests the order of
   supervised actions. There is no live rollout from an intermediate
   state and no additional information at inference.

Use 16 intervention and 48 common replay examples per update, gradient
clip one, equal weight per tactic sequence and the final checkpoint.
Compare verified solves at eight expansions on the 512 repeated
files with seed 7331, including gains, losses and multistep counts.
Check human-reference loss and proposal diversity. Report exploratory
intervals by resampling files with all models together, 20,000 draws,
seed 20261230. These omit seed and model-selection uncertainty.
Reserve the second 512 for checking a locked contrast. Failure of an
arm to beat the unchanged parent matters even when a control fares
worse. Do not choose among variants on a benchmark.

**G diagnostic complete, 14:10 UTC.** The unchanged parents with early
inventory checks kept five strict successes and added four. None of
the nine paths required multiple proposals. Of 868 attempts, 570
had no accepted move and no close. All 868 first calls matched the
baseline. Details and caveats are in the [game report](GAMES.md).

**T started, 14:10 UTC.** Bound all eight re-fit hashes and four
original parents before launching the 12 Valid cells. On the original
512-file training panel the paired +20 versus replay is +0.98 percentage
points with a descriptive 95% file bootstrap interval of −0.10 to +2.10.
The +21 against the parent is +1.03 points [−0.05, +2.10]. Each interval
holds the four models and search seed fixed.

#### T complete · 30 December 15:31 UTC

| Parent | Unchanged | Replay | Student | Won / lost vs replay | Won / lost vs unchanged |
| --- | ---: | ---: | ---: | ---: | ---: |
| D8 s1 | 44 | 49 | 52 | 8 / 5 | 13 / 5 |
| D8 s2 | 43 | 41 | 40 | 4 / 5 | 6 / 9 |
| R-LN s1 | 46 | 46 | 46 | 8 / 8 | 10 / 10 |
| R-LN s2 | 41 | 40 | 45 | 13 / 8 | 12 / 8 |
| Sum over 976 | 174 | 176 | 183 | 33 / 26 | 41 / 32 |
| Distinct problems out of 244 | 71 | 75 | 76 | | |

The student gained 0.72 percentage points against replay, 95% paired
bootstrap interval [−0.72, +2.25]. Against the unchanged parent it
gained 0.92 points [−0.82, +2.77]. Resample the 244 statements jointly
across the four models with the procedure in H. Intervals condition on
these models and one search seed. The replay comparison changed 59
model outcomes on 45 distinct statements. Only two of four cells
favored EI and one tied. This is inconclusive.

The prior C1b student total was 171, compared with 174 for replay.
All four original parent counts reproduced exactly here. The absolute
difference of 12 student solves spans two studies, with different
training procedures and hardware. We have no paired comparison to
those historical student predictions. Keep the C1b decision unchanged.

Multistep proofs numbered 16, 12 and 17 for the parents, replay and
EI. Searches without a successful nonclosing move or a close numbered
191, 192 and 171. Mean distinct candidates per policy call were 5.97,
5.98 and 6.09. Most solves used one proposal, including compound
tactics. There were 107 tactic timeouts and zero integrity failures.
The 2,928 searches used 4,853 GPU-lock seconds and 37,040 CPU seconds.

#### A2 started · 30 December 15:31 UTC

R-LN s1 began with its separate eight-expansion prefix audit. Both
collectors use identical targets, decoder, budget, diversity rule
and seed. Compare their overlap before fitting H.

### S · Can a verified prefix make a training exercise easier?

At the owner's direction the game experiments are finished. Use
synthetic exercises derived only from historical training files. In
addition to H's order comparison, test actual rollouts from intermediate
states. This diagnostic fits inside the handoff margin.

Use all 303 D8 s1 verified proofs with at least two proposals. Replay
the prefix in the original environment, leaving the final action hidden.
For the 86 with at least three actions also leave the final two hidden.
Check the ordered goals at the root and after every supplied step.
Give R-LN s1 up to eight DIV expansions from that point with seed 8119.
Only count independently cold-verified proofs of the original target,
including the prefix. Record wins and losses against R-LN's unassisted
eight-expansion prefix on the same tasks. Report rescues among its
32-expansion failures and the number of new state–action pairs.

These are teacher-selected exercises. Hints cost additional teacher
search and replay. A rescue measures the value of supplied intermediate
states, not independent solving or learning. Keep the rollout results
separate from H's two original practice orders and all evaluations.
For January, distinguish a lack of suitable exercises from a lack of
transfer even after practice. Use the latter comparison to decide
whether to try more rounds. Target cost here is 0.25 GPU-lock hours
and two CPU core-hours.

**A2 batch check.** One R-LN search stopped after 23 expansions
with a bad driver status, no close and no verified proof. The recorded
status counter does not identify the exact cause. Exclude the whole
search. Require full coverage, verified trajectory checks and zero
path extraction errors for all retained proofs. No retries.

#### A2 complete · 30 December 18:24 UTC

R-LN s1 closed 749 and verified 464 over 2,048 training problems.
The two collection batches used 10,159 GPU-lock seconds and 80,313
CPU seconds with 225 tactic timeouts. All 64 shorter audits agreed
with the corresponding longer prefixes. Both batches completed all
eight lanes and each stopped its controller at the final integrity
check. One unverified trajectory per batch returned a bad driver
status. Quarantine both entire rows, keep them as non-solves in the
denominator, and do not rerun them. Independent review found zero
path faults in the 464 retained proofs.

| Teacher expansions | D8 verified | R-LN verified | Both | Union | Distinct path pairs | Absent from eligible human pairs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 752 | 381 | 342 | 791 | 1,200 | 414 |
| 16 | 844 | 428 | 384 | 888 | 1,495 | 568 |
| 32 | 914 | 464 | 428 | 950 | 1,720 | 681 |

At 32 the second teacher added only 36 solved targets beyond D8,
yet contributed 395 additional distinct pairs, of which 364 were
new against the eligible human pool. Collecting different proofs
of common targets can be valuable even when target coverage barely
changes. Of 520 pairs added by expansions 9–32, 267 were new against
the human pool. These are measured yields before student training.

The 32-expansion B-samp pool contains 1,494 states, 1,166 with at
least two labels and 255 without matching human actions. The eight-
expansion version contains 1,044 states. A+x samples 4,028 human pairs
on the 1,239 matched states. For the order comparison, 1,166 pairs
are one step from closure, 418 two steps away and 136 farther back.
Five pairs appeared at several distances and take the minimum.

**S launched, 18:26 UTC.** An initial preflight stopped before the GPU
request because a digest helper expected a path object. Corrected the
argument conversion and rechecked all bindings before the first search.

#### S complete · 30 December 18:34 UTC

| Teacher path population | Unassisted at 8 | Unassisted at 32 | Two hidden at 8 | One hidden at 8 |
| --- | ---: | ---: | ---: | ---: |
| At least two proposals (303) | 58 | 85 | — | 152 |
| At least three proposals (86) | 8 | 16 | 27 | 50 |

One and two refer to teacher moves removed from the end. The student
can take more moves. Against starting at the root with eight expansions,
hiding the last move gave 98 gains and four losses on the 303, including
78 completions of tasks unsolved from the root even at 32. On 79 of
the 152 completions the suffix differed from the teacher's. On the same
86 longer proofs, one hidden move won 25 and lost two against two hidden
moves. Across both exercises 109 distinct suffix pairs were absent from
both unassisted collector pools. There were 17 tactic timeouts and zero
integrity faults in 477.5 GPU-lock seconds and 3,809.1 CPU seconds.

These results support using verified prefixes to vary exercise difficulty.
They provide no evidence yet of learning or unassisted transfer.

#### S2 · Fit on student completions at matched states

Compare the ordered H arm to a version with the same 8,192 practice
states in exactly the same order, replacing a teacher action with the
first action of a verified student suffix whenever they differ at the
same boundary. This changes 93 distinct pairs, including 86 replacements
absent from both collector pools. Of the changes, 64 came from failures
at the root at eight expansions and 54 from failures at 32. Retain
collisions. The new pool has 1,713 distinct pairs. The two seeds change
443 and 455 slots respectively, with 2,831 and 2,738 fewer character
and EOS labels. Match steps, replay, learning rates and student depths.
Evaluate from the root without hints. This measures label replacement
at the assisted boundary. It does not test a full online curriculum.

**B-samp fits began at 18:34 UTC.** Run the three longer variants on
the first seed of each architecture, then the two H orders and S2.
Repeat with the second seeds. Keep the fresh panel closed until the
comparison is fixed. Give the added S2 arm priority over the optional
novelty-only fit in the [handoff plan](STATUS.md).

#### First B-samp comparison and a shorter follow-up · 30 December 19:06 UTC

The first D8 s1 A+x and B-samp(32) fits passed the initial loss and
checkpoint checks. On the 512 repeated files they solved 126 and 134
versus 194 for the unchanged model. B-samp gained 26 and lost 18
against A+x, but gained six and lost 66 against the parent. NLL rose
by 0.0521 and 0.0517 nats per token. Distinct proposed tactics per
call fell from 4.93 to 2.85 and 2.93. Both arms lost substantial
capability on this panel. Complete the paired repeats.

**Shorter schedule.** Replace the optional novelty-only arm with
A+x, B-samp(8) and B-samp(32) under H's 512-step schedule. All
three take the same first 8,192 practice draws, same replay rows and
same depth draws as the first 512 steps of their respective long
versions. Use the parent's optimizer moments, peak 1e-5 and the H
learning-rate schedule. This changes the entire update recipe, so
a difference from 3,000 steps cannot identify a single cause. Check
per-update supervised lengths against the long runs and evaluate
without hints. This also provides a same-schedule human comparator
for H. Its 1,239-state pool is an exposure control with different
state frequencies, not an exact counterfactual at novel states.
The added twelve cells are projected to use about three GPU-lock
hours. Reduce the prefix audits to the first 64 fresh rows per cell,
independently at eight against the full 32, to protect the margin.

#### Both first-seed long runs complete · 30 December 19:58 UTC

| Updated for 3,000 steps | D8 s1 | R-LN s1 | Combined | Distinct proposals per call | No open successor and no close |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unchanged | 194 | 113 | 307 | 5.15 | 119 |
| A+x | 126 | 74 | 200 | 2.94 | 295 |
| B-samp(8) | 139 | 88 | 227 | 3.12 | 249 |
| B-samp(32) | 134 | 88 | 222 | 3.04 | 245 |

All six fits and evaluations finished with 3,072 searches and no
integrity faults. B-samp(32) gained 46 and lost 24 against A+x but
gained 17 and lost 102 against the parent. Of those 102 losses, 68
had taken one proposal for the parent and only two involved a timeout.
Changing teacher budget from eight to 32 gained 31 and lost 36.
The loss of diversity is an association across different search
trajectories. It may reflect both the model and the visited states.

**H, S2 and short updates began at 20:03 UTC.**

#### P · Proof simplification diagnostic

In response to the [January decisions](https://github.com/plumsirawit/learned-variable-recurrence/blob/b9a2a19f/reports/handoff/notes_from_director/2026-12-30_january_recipe_decisions.md),
check whether [NanoProof](https://arxiv.org/pdf/2610.11605)'s idea of
pruning unnecessary moves before replay yields many shorter proofs
here. Use our linear action sequences. Of 442 multistep training
proofs from the two collectors, 428 have distinct target and tactic
sequences. Reverify each original independently, then try deleting
each nonfinal proposal from left to right once. Keep a deletion only
on a fresh full-file verification, and try subsequent deletions on
the shortened path. At most 998 CPU checks, zero GPU time. This
does not rewrite composite tactics, reconstruct the states for
training, change a fit, or establish minimality.

#### P complete · 30 December 20:22 UTC

All 428 originals passed again. Of 570 full-file deletion attempts,
62 succeeded. This shortened 62 proofs (14.5%) and reduced 28 to one
move. Of the 62 shortened proofs, 54 differed from every original
proof recorded on that target. Removing the first move worked 41 times.
We saved 62 of 998 proposals and 1,176 characters including EOS.
The full audit used 2,504 CPU seconds, with zero timeouts. Within
D8, 36 of 303 shortened. Within R-LN, 27 of 139 shortened. Fourteen
proofs overlap. Recommend a bounded simplification pass and fresh
replay of the resulting states, with the original retained for audit.

#### H warmup audit and token-weighted check · 30 December 20:24 UTC

D8 s1 verified 188 shuffled and 186 staged against 194 for the parent.
The schedules matched on all examples, per-example learning-rate sums,
total labels, depths and warmup and cooldown draws. The stronger
numerical check failed. The first losses were identical, the first
gradient norms differed by 0.00000131, and 63 of 64 warmup losses
differed, by at most 0.00182. These runs used ordinary bf16 training
without deterministic algorithms. Preserve the audit failure. The
numbers include run-to-run variation before order changes. Continue
the original design for both seeds and report this limitation.

**K, after the repeats.** Test the alternative of weighting each
supervised character including EOS equally, as in the original
fixed-dose update. Equal weight per tactic can increase the influence
of very short actions. Reuse the exact practice and replay rows of
shuffled, ordered, A+x and B-samp(32) under the 512-update schedule.
Require deterministic PyTorch algorithms for this block. Compare
ordered against shuffled within K and check equal warmup losses and
gradient norms before scoring ordered. If deterministic training is
unavailable, record that and stop K. Do not treat K versus H as a
clean loss ablation because the numerical mode also changes. Estimated
additional cost about three GPU-lock hours before the handoff margin.

#### S2 early read · 30 December 21:46 UTC

Across D8 and R-LN seed one, assisted-boundary labels gained five
solves per model over the same ordered inputs. Combined, 23 gains
and 13 losses give +0.98 points (paired 95% file bootstrap −0.20
to +2.15). Against the unchanged parents the result was 309 versus
307, 41 gains and 39 losses. Both intervals include zero. The order
alone gained two net over shuffled. The R-LN warmup also differed
numerically on 63 of 64 steps (maximum 0.00104). Both architectures
passed row, replay, total label and schedule audits.

Include the assisted-boundary arm in K to check whether substituting
a shorter action benefits from equal tactic weighting. This adds four
short runs, an estimated 0.7 GPU-lock hours. The longer schedules and
the first-seed short schedules finished faster than projected. Keep
the whole second seed block unchanged. The fresh panel remains sealed.

#### First short block complete · 30 December 21:48 UTC

| 512-step schedule | D8 s1 | R-LN s1 | Combined | Distinct proposals per call |
| --- | ---: | ---: | ---: | ---: |
| A+x | 168 | 83 | 251 | 3.10 |
| B-samp(8) | 175 | 90 | 265 | 3.25 |
| B-samp(32) | 174 | 96 | 270 | 3.31 |
| Verified pairs, shuffled | 188 | 109 | 297 | 3.90 |
| Verified pairs, ordered | 186 | 113 | 299 | 3.92 |
| Ordered with student substitutions | 191 | 118 | 309 | 3.92 |

All 6,144 searches passed the integrity checks. The deeper teacher
added five net versus the shallower one (25 gains, 20 losses).
All six short versions of the longer fits matched their first
512 batches on label counts, depths and planned draws. Second seeds
started at 21:48 UTC.

### Second seeds complete · 31 December 00:56 UTC

The 36 fits and 18,432 repeated-panel searches to date took 6.28
GPU-lock hours and 33.78 CPU core-hours. All 36 updates passed the
weight and initial-loss checks. Each parent had the same 512 files.
Report totals across 2,048 paired cases. For each bootstrap draw
resample files with all four observations attached. Intervals describe
file sampling conditional on these fits. They do not account for
selecting variants or uncertainty over seeds.

| Recipe | D8 s1 | D8 s2 | R-LN s1 | R-LN s2 | Total | Distinct proposals per call |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Parent | 194 | 211 | 113 | 111 | 629 | 5.19 |
| 3,000 A+x | 126 | 128 | 74 | 74 | 402 | 2.90 |
| 3,000 B-samp(8) | 139 | 139 | 88 | 82 | 448 | 3.05 |
| 3,000 B-samp(32) | 134 | 148 | 88 | 79 | 449 | 3.00 |
| 512 A+x | 168 | 171 | 83 | 74 | 496 | 3.08 |
| 512 B-samp(8) | 175 | 174 | 90 | 85 | 524 | 3.24 |
| 512 B-samp(32) | 174 | 179 | 96 | 94 | 543 | 3.29 |
| 512 shuffled | 188 | 198 | 109 | 108 | 603 | 3.86 |
| 512 ordered | 186 | 196 | 113 | 112 | 607 | 3.89 |
| 512 ordered plus substitutions | 191 | 196 | 118 | 112 | 617 | 3.89 |

- At **both schedules**, B-samp(32) won against A+x by 47 net, with
  a positive margin in every cell. But against the parents it lost
  180 net at 3,000 and 86 at 512. Do not adopt either directly.
- Amplifying the teacher gained one net at 3,000 (69 gains, 68 losses)
  and 19 at 512 (63, 44, paired 95% interval −0.15 to +2.00 points).
- Ordering alone gained four net (38, 34), −2 on both dense seeds
  and +4 on both recurrent seeds. The two seed-two runs again passed
  the exposure audit but missed bitwise equality on 63 warmup losses,
  with maximum differences of 0.00111 and 0.00106.
- Replacing teacher actions at assisted boundaries gained 10 (45, 35)
  over order alone. Both second seeds tied, so the first-seed lead did
  not repeat. Against the parents, the substitutions lost 12 (77, 89,
  interval −1.86 to +0.68 points), with −18 on D8 and +6 on R-LN.
- K began at 00:56 UTC with deterministic algorithms enabled.

## Closeout

**31 December 2026, 02:44 CET · stopped at the owner's request.**
See [Ralph's report for Dante and the next agent](JANUARY_RECIPE.md).
The original repeated-panel comparison and four deterministic
follow-ups completed, for 40 fits and 20,480 evaluations. The last
human-only evaluation finished all 512 keys with no integrity fault.
The stop assertion prevented every remaining launch. The ticket and
controller lock were released. The old ETA and remaining queue are
superseded.

| D8-42M s1, character-weighted | Verified out of 512 | Gains / losses vs human A+x |
| --- | ---: | ---: |
| Parent | 194 | 15 / 19 |
| A+x | 198 | — |
| Shuffled | 222 | 26 / 2 |
| Ordered | 225 | 30 / 3 |
| Ordered plus student substitutions | 224 | 31 / 5 |

Shuffled and ordered had identical warmup losses and gradient norms.
All four completed fits matched the earlier exposure schedules.
These results are from a single model on a reused panel. The 16
other character-weighted fits, fresh-file comparison, and final
Valid study did not run. Earlier fixed-dose Valid results remain
separate. No January experiment follows automatically.
