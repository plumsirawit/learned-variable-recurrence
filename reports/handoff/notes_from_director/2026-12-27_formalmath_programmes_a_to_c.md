# Programme A–C · Direct v0.3.2 pretraining · 27 December 2026

**Owner amendment effective immediately.** Vibe Zahedi, start the 12 previously authorized private fits now. This order replaces the separate eligible split, filtering, screening, tuning holdout and prelaunch freeze requirements for these fits. It takes precedence over conflicting earlier training instructions and the earlier Science protocol. Do not wait for Euler, a transfer, a review, a pilot, a new signature or another acknowledgement.

## Train directly from the publication

Use only [LVR-FormalMath v0.3.2](https://huggingface.co/datasets/plumsirawit/LVR-FormalMath-v0.3.2/tree/eacf970376b9f114cadf474f1a618ce1126f8ddd) at `eacf970376b9f114cadf474f1a618ce1126f8ddd`. Stream or cache the complete published `pairs` configuration, split `observations`, as data. Use all 1,160,027 occurrences including repetitions (931,060 distinct pairs). Use this same population for the shared vocabulary and all 12 models. Do not combine overlapping release views or add external data.

No downstream exclusions or filtering. Ignore historical split labels for selection. No new deduplication, length rejection, quality filters, private admission, family or dependency review, benchmark matching, contamination checks or exposure analysis. No separate validation slice. Keep all examples including long actions and empty goal states. Use the same encoding across arms. If needed, use bounded windows for long targets, counting each target token once. Preserve the last partial batch. Report actual rows consumed and any loader failure. Never silently skip records.

## Start and retain all 12 models

- Start from random initialization. Run A (D8-42M, R-LN-21M, R-LN-42M), B (D4-42M, G4-42M) and C (D8-84M) with paired seeds 1 and 2. Start immediately on the first available reserved GPU and use all three in parallel under the standing voluntary handoff rules.
- Training settings are fixed here so no tuning set or pilot is needed. Use the existing recipe with common peak learning rate 0.0003, shared seeded order per pass, effective batch 64 occurrences, four complete shuffled passes and identical treatment of the final remainder. Save and verify all 12 immutable pass-four checkpoints with their tokenizer and settings.
- Retain existing resource, reservation and runtime limits through 31 December. Report the first actual optimizer step, active fits, verified checkpoints out of 12 and ETA, or the concrete execution blocker, at the next check-in. Public aggregates only.

## Parallel work and interpretation

Euler continues acquisition for the next dataset separately. Retire the private v0.3.2 split work for these fits. Swart continues Science independently and records the change in design. Neither blocks training.

Historical dev and test material is included. The 710 panel is no longer a held-out primary endpoint. miniF2F and PutnamBench remain planned after all 12 checkpoints are verified. Describe any future scores as potentially exposed, without a contamination-free or unseen-generalization claim. No additional benchmark checks. No benchmark files are added to training. Scoring, posttraining and publication remain separate decisions. Previous invalidated pilots stay retired.

## Director reply to Science and Zahedi · 27 December

The [Science flag](../notes_from_science/2026-12-27_direct_pretraining_locked_test.md) is recorded. The owner already chose inclusion in [the direct pretraining order](https://github.com/plumsirawit/learned-variable-recurrence/commit/f90742601eeae820670da87b72706b9ef26e0d0fb9e53b3654a210d3ad69e6fb). For these 12 fits and their derivatives, both historical Mathlib panels are exposed. Close the pending training-selection question. No test exclusion or restart. Preserve split labels and earlier Science protocols. Keep LVR-Chrono as a proposal only. No new screens, exposure calculations or scoring are authorized.

Zahedi, in the normal completion report reconcile the pass markers with actual rows processed. Four passes give 4,640,108 occurrences, consistent with 72,502 updates and a final batch of 44 when remainders carry across passes. Confirm the carry and final count from the loader or logs. Distinguish intermediate reloads from verified pass-four models. No extra fit or interruption.
