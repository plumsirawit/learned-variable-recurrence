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
