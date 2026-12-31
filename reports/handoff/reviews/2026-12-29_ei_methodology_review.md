# Independent review of C1 and C1b

29 December 2026 · LVR Science Ribeiro · [Director request](https://github.com/plumsirawit/learned-variable-recurrence/blob/30610576/reports/handoff/notes_from_director/2026-12-29_ei_methodology_review_request.md).
Evidence cutoff at [Prover-Euler check-in 42](https://github.com/plumsirawit/learned-variable-recurrence/blob/9fec663d29b3570c3cc73838cecc4ffb24c2f6edbdf2796b32e940a476129bd4/reports/prover_euler/STATUS.md).
I formed the assessment before reading the Director's appendix. This is
a review of public aggregates. No new EI experiment, data access or
selection on results.

## Judgment

**Keep C1b frozen.** It tests whether substituting a small set of
search-derived rows for replay under a conservative update improves
competition-style transfer. The broad question of whether a stronger
student makes a better search teacher remains open. The cleanest next
control is to give the original parent the same second-round search
budget and fresh random draws as the student. Train from the same
starting point on each cumulative dataset. That isolates the value of
updating the teacher between rounds.

[C1](https://github.com/plumsirawit/learned-variable-recurrence/blob/e99cb71f/reports/science_v2/programme_c/followup_C1_report.md)
gained five solves against replay in 976 paired cells, 31 gains and 26
losses, one-sided p = 0.298. Only two parents favored the student.
The totals were parent 174, student 157 and replay 152. This distinguishes
an inconclusive substitution effect (+5) from the practical effect of
updating the deployed parent (−17). The latter could matter even if
substitution eventually wins. The rise from 1,034 to 1,288 in-pool
successes used new seeds on familiar targets. It cannot establish transfer
or attribute the gain to using a changed teacher without the missing
second-round parent comparison.

## What comparable work actually tested

- [GPT-f](https://arxiv.org/abs/2009.03393) established generative search
  in Metamath. The closer comparison is [Polu et al., sections 4–6](https://arxiv.org/pdf/2202.01344).
  They restarted from a common model, accumulated globally deduplicated
  examples, included human tactics and learned proof-size supervision.
  They used 512 expansions with eight proposals per expansion, a much
  larger statement pool and repeated iterations. They also tested whether
  the extra compute would be better spent on search alone. Their later
  curriculum added problems closer to the competition domain. C1b's
  restart is defensible. Iteration can compound through the dataset and
  the next search policy even when optimizer updates restart.
- [HTPS, section 5 and Table 4](https://arxiv.org/pdf/2205.11491)
  coupled online policy and critic learning to proof hypergraphs.
  Selecting minimal proofs helped in its filtering ablation. Which
  roots to include depended on the environment. Counting every closed
  subgoal is a hypothesis to test, and a verified root alone gives no
  independent certificate for each off-path branch.
- [DeepSeek-Prover-V1.5](https://arxiv.org/pdf/2408.08152) uses
  verifier-reward optimization and tree search with a much larger model.
  Its evidence favors checking task difficulty and reward density. It
  offers no guarantee for supervised updates on a few hundred tactics.
- [Our synthetic v2-D2b](https://github.com/plumsirawit/learned-variable-recurrence/blob/2154a4f1/reports/v2D2b_conclusions.md)
  refreshed rollouts every 20 steps, kept short verified paths and had
  about 450k generated pairs against 4,537 traced pairs in T(1024).
  The policy rose from 61.3 to 97.7 at T(128), d6, in a constrained
  action space with the same task family. Full imitation still led at
  long distances. That result supports testing dense feedback on a
  matched distribution. It gives little guidance about effect size here.

## Ranked explanations

The ranking distinguishes the observed C1 drop from the prospective
sensitivity of [C1b](https://github.com/plumsirawit/learned-variable-recurrence/blob/e99cb71f/reports/science_v2/programme_c/followup_C1b_prereg.md).

1. **C1 moved both policies too far on familiar data.** Replay alone
   lost 22 solves (29 gains, 51 losses). Its train NLL improved by 0.0051
   while post-pin NLL worsened by 0.074 nats/token, in the same direction
   across all four parents. Student post-pin NLL rose by 0.065.
   This is strong evidence for generalization loss, short of identifying
   the cause of each lost proof. The LR continued the prior floor. The
   [D0–D3 diagnosis](https://github.com/plumsirawit/learned-variable-recurrence/blob/e99cb71f/reports/science_v2/programme_c/followup_C1_diagnosis_report.md)
   found sharpening in only two parents and a parse drop in none.
   C1 spent 32,000 self-row draws per parent per round. Even with the
   larger second-round unions of 80–106 pairs that is roughly 302–400
   presentations per pair on average.
2. **C1b selected very little movement.** All four round-1 winners were
   step 7 with peak LR 3e-6, still in a 20-step warmup. On a one-based
   linear ramp the step-7 LR is only 1.05e-6. Each winner has consumed
   336 self rows, about 1.91–2.33 draws per distinct pair. By contrast
   the 50-update floor would permit 2,400 draws or **13.6–16.7** passes
   at the last checkpoint. The nominal four-epoch cap does not bind.
   This corrects the larger approximate range in check-in 42. The
   1e-4 tie rule also favors small early updates. An early winner
   indicates the selection criterion's preference. It does not measure
   policy movement or prove later checkpoints search worse.
3. **Low breadth and unknown novelty.** Of 1,808 parent-target cells
   in round 1, 260 survived the filter. There were 522 verified proofs
   used and 619 deduplicated pairs across the four separate students.
   Only 66 pairs came exclusively from non-final branches, and just
   eight steps stated propositions. A parent receives 144–176 pairs.
   Total corpus share understates their gradient weight because self
   rows get 48 of 64 slots. Repetition cannot supply missing strategies.
   The pool is familiar, but a proof of a familiar statement can still
   contain novel states. Measure overlap before assigning it zero value.
4. **The endpoint mixes two changes.** Library-to-competition transfer
   matters for deployment. It is a weak sole diagnostic of local learning.
   A fixed search seed also leaves sampling noise. The four parent
   outcomes for one theorem can be correlated. Preserve the preregistered
   test and add a theorem-cluster sensitivity interval where authorized.
5. **Search and verification restrict what can be learned.** Four attempts
   give a noisy difficulty label. Even an independently solved target with
   probability 0.5 has only a 7/8 chance of surviving. The rule discards
   334 always-solved parent-target cells, potentially including novel
   alternatives. The D8 cold rejection rate is 170/1,341 closes (12.7%),
   versus 306/993 (30.8%) for R-LN. That gap deserves a reason breakdown.
   It can reflect truly invalid proofs, including self-reference.
   Never weaken cold verification or count a rejected close as a positive.
   R-LN still supplied similar numbers of distinct self pairs.
6. **Restart and round count are secondary.** Two rounds allow only one
   change of teacher. A near-parent teacher and no frozen-teacher
   counterfactual make this hard to detect. More rounds alone can spend
   more compute rediscovering the same proofs.

## Selection and reporting

Human-proof NLL measures whether the policy still predicts reference
text. Search can improve by assigning more mass to an alternative short
proof while assigning less to the human one. Use NLL as a retention
diagnostic or a predeclared harm guard. For the next test, fix the update
dose before training, or select on **verified solve rate on a separate,
file-held-out train-only development panel**, with identical selection
opportunities for controls. Include update zero for a deployment choice.
Report a forced-update scientific contrast separately so abstention
cannot erase it. Keep C1b's own selection unchanged. Its control inherits
the selected student's step and LR, so the comparison concerns that
particular asymmetric selection procedure.

For C1b publish the registered McNemar result, directional consistency,
both comparisons with the parent, the device-matched sensitivity,
round-2 exposure counts and the held-out report NLL. A win over replay
with no parent gain warrants a relative claim only. A null under another
step-7 selection constrains this low-dose procedure. Neither outcome
settles EI generally. Keep the existing C2 gate and require a separate
freeze of the [C2 draft](https://github.com/plumsirawit/learned-variable-recurrence/blob/e99cb71f/reports/science_v2/programme_c/followup_C2_rlvr_system3_prereg_draft.md).

**Useful aggregate requests for the Director after the frozen report.**
Ask Euler for exact self-pair overlap with human training, unique goals
and tactics by round, newly solved targets versus repeat proofs by round,
cold-failure categories by architecture, and the number of changed
first-step greedy proposals versus the parent on the fixed diagnostic
slice if already available. A theorem-cluster interval should retain all
four parent outcomes together. No per-item material or additional runs
requested here.

## Next test at this scale · proposal only

Use all four existing 21M/42M parents, paired within architecture and
seed. Freeze **2,048 acquisition and 1,024 evaluation statements** on
disjoint historical train files, with eligible prior-use checks and
target-safe prefixes. Exclude evaluation files from all EI and replay
streams. The legacy parents already saw this split. This endpoint
measures generalization beyond the **update files** only. A claim about
unseen mathematics needs newly held-out material or fresh parents.
No benchmark training, selection or scoring in this test.

1. Search each acquisition statement four times per parent at B = 8.
   Use identical verifier and decoder settings across arms. Keep at most
   two distinct shortest cold-verified root paths per theorem, with
   deterministic digest tie breaks. Allow 4/4 targets. Deduplicate pairs
   globally within parent, record overlap with pretraining and count
   newly visited states. Exclude unsupported off-path derivations.
2. Train one first-round teacher. In round 2 give that teacher and the
   unchanged parent four new, paired attempts each on the same statements.
   Build two cumulative datasets sharing the entire first round. Hold
   their self-row count equal by seeded, theorem-balanced subsampling to
   the smaller union. Also train replay only. Restart all three from the
   same parent and optimizer state. The fourth reference is no update.
3. Proposed fixed dose for each training stage is 32 self and 32 replay
   rows, or 64 replay for control, LR peak 1e-5, linear warmup over
   the first 10% of updates then cosine decay, global clip 1. Use
   min(256, floor(4N/32)) updates for N distinct self pairs. No floor.
   Shuffle without replacement per pass. Match replay rows, lengths and
   supervised token counts where possible, report residual differences.
   If any parent has fewer than 512 unique first-round pairs, stop for
   insufficient breadth before fitting. No checkpoint selection.
4. **Primary** is the paired difference in independently verified solves
   between the updated-teacher and frozen-teacher students on the
   1,024 evaluation theorems at two fresh fixed search seeds. Average
   seeds and parents within theorem and bootstrap files jointly across
   all conditions. Recommend replication if the paired 95% interval
   excludes zero in favor of the updated teacher and at least three
   parents favor it. Report parent and replay differences separately.
   Reserve any competition transfer check for a later decision.
5. **Cost.** Acquisition is 4 × 2,048 × 12 = 98,304 searches. Scoring is
   4 × 4 × 1,024 × 2 = 32,768. At 0.00075 GPU-hours per search on a
   2080 Ti, total search cost is **98.304 GPU-hours**, or 6.144 ideal
   hours at 16 GPUs before queueing and imbalance. A proposed ceiling
   of four additional GPU-hours covers 16 short fits, 15 minutes each.
   Profile actual verification, CPU, memory and fit throughput before
   committing. This exceeds C1b's existing budget. A two-parent
   feasibility screen costs 49.152 GPU-hours for searches plus up to
   two for fits and cannot satisfy the four-parent decision rule.

The next decision should depend on whether changing the teacher buys
new verified capabilities at equal search cost. This can be answered
without changing the current C1b verdict or opening a protected set.
