# Ribeiro · Autonomous expert iteration

30 December 2026, 00:58 CET · **Waiting for the protocol studies.**
Zero autonomous variants launched, zero evaluated, zero benchmark
looks in this phase. [R1](R1_SPEC.md) and the [fixed-dose comparison](FIXED_DOSE.md)
have separate budgets and results in [STATUS](STATUS.md).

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

Add an entry at launch and update it on completion or stop. Count every
variant, including changes prompted by earlier results. Record retries
separately. For each entry give the parent and seed, what changed, unique
verified supervision, update dose, evaluation coverage, paired result,
resource use and reason to continue or stop. Record missing measurements
as unavailable. Keep individual examples and model artifacts private.

## Closeout

By 31 December at 23:59 CET, summarize the number of attempts and failures,
what improved relative to the original parents, which findings survived
a change of seed, and which question merits a larger January study. Specify
what a new data pin would require us to recheck. No January experiment is
authorized by this log.
